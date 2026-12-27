use std::net::{IpAddr, SocketAddr};

use base::{config::keys, message_proto::*};
use hbb_common::{
    anyhow::{anyhow, Context},
    bail,
    config::{Config, LanPeers, PeerConfig, CONNECT_TIMEOUT, READ_TIMEOUT, RELAY_PORT},
    protobuf::Message as _,
    sodiumoxide::crypto::sign,
    tcp, timeout,
    tokio::net::TcpStream,
    ResultType, Stream,
};

pub fn enabled() -> bool {
    cfg!(all(feature = "lan-only", not(target_os = "ios")))
}

pub fn is_local_address(ip: IpAddr) -> bool {
    match ip {
        IpAddr::V4(ip) => ip.is_private() || ip.is_loopback() || ip.is_link_local(),
        IpAddr::V6(ip) => ip
            .to_ipv4_mapped()
            .map(|ip| is_local_address(IpAddr::V4(ip)))
            .unwrap_or_else(|| {
                let prefix = ip.segments()[0];
                ip.is_loopback() || prefix & 0xfe00 == 0xfc00 || prefix & 0xffc0 == 0xfe80
            }),
    }
}

pub fn parse_endpoint(peer: &str) -> ResultType<SocketAddr> {
    let peer = peer.trim();
    let endpoint = peer
        .parse::<IpAddr>()
        .map(|ip| SocketAddr::new(ip, (RELAY_PORT + 1) as u16))
        .or_else(|_| peer.parse::<SocketAddr>())
        .context("Enter a private LAN IP address, optionally followed by a port")?;
    if endpoint.port() == 0 || !is_local_address(endpoint.ip()) {
        bail!("Only private LAN, link-local and loopback addresses are allowed");
    }
    Ok(endpoint)
}

pub fn resolve_peer(peer: &str) -> ResultType<SocketAddr> {
    if let Ok(endpoint) = parse_endpoint(peer) {
        return Ok(endpoint);
    }
    for discovered in LanPeers::load().peers {
        if discovered.id == peer {
            for ip in discovered.ip_mac.keys() {
                if let Ok(endpoint) = parse_endpoint(ip) {
                    return Ok(endpoint);
                }
            }
        }
    }
    bail!("The device has no reachable LAN address. Enter its LAN IP address.");
}

pub fn prepare_host() {
    set_listener_ready(false);
    let (_, public_key) = Config::get_key_pair();
    Config::set_option(
        keys::OPTION_LAN_IDENTITY_KEY.into(),
        crate::encode64(&public_key),
    );
    for key in [
        keys::OPTION_DIRECT_SERVER,
        keys::OPTION_ENABLE_LAN_DISCOVERY,
    ] {
        if Config::get_option(key).is_empty() {
            Config::set_option(key.into(), "Y".into());
        }
    }
    let address = default_net::get_interfaces()
        .into_iter()
        .find_map(|interface| {
            interface.ipv4.into_iter().find_map(|ip| {
                (ip.addr.is_private() || ip.addr.is_link_local()).then(|| ip.addr.to_string())
            })
        });
    if let Some(address) = address {
        Config::set_option("local-ip-addr".into(), address);
    }
}

pub fn set_listener_ready(ready: bool) {
    if enabled() {
        Config::set_option(
            keys::OPTION_LAN_LISTENER_READY.into(),
            if ready { "Y" } else { "N" }.into(),
        );
    }
}

pub fn listener_ready() -> bool {
    Config::get_option(keys::OPTION_LAN_LISTENER_READY) == "Y"
}

pub fn apply_profile(config: &mut PeerConfig, profile: &str) -> ResultType<()> {
    let quality = match profile {
        "text" => 100,
        "video" => 85,
        "game" => 70,
        _ => bail!("Unknown LAN quality profile"),
    };
    config.image_quality = "custom".into();
    config.custom_image_quality = vec![quality];
    config.view_style = "adaptive".into();
    config.show_quality_monitor.v = true;
    config
        .options
        .insert(keys::OPTION_CUSTOM_FPS.into(), "60".into());
    config
        .options
        .insert(keys::OPTION_CODEC_PREFERENCE.into(), "auto".into());
    config.options.insert(
        keys::OPTION_I444.into(),
        if profile == "text" { "Y" } else { "N" }.into(),
    );
    config
        .options
        .insert(keys::OPTION_LAN_PROFILE.into(), profile.into());
    Ok(())
}

pub async fn connect(peer: &str) -> ResultType<(Stream, Vec<u8>)> {
    let endpoint = resolve_peer(peer)?;
    let config = PeerConfig::load(&endpoint.to_string());
    let key = config
        .options
        .get(keys::OPTION_LAN_PEER_KEY)
        .ok_or_else(|| {
            anyhow!("Pair this device with the public key displayed on the controlled device first")
        })?;
    let key = crate::decode64(key.trim()).context("Invalid pairing public key")?;
    let public_key = sign::PublicKey::from_slice(&key)
        .ok_or_else(|| anyhow!("The pairing public key must contain 32 bytes"))?;
    let socket = timeout(CONNECT_TIMEOUT, TcpStream::connect(endpoint)).await??;
    socket.set_nodelay(true)?;
    let local = socket.local_addr()?;
    let mut stream = Stream::from(socket, local);
    secure_stream(&mut stream, &public_key).await?;
    Ok((stream, key))
}

// Reuse RustDesk's signed-identity and negotiated stream-key exchange. The identity
// is pinned locally instead of being vouched for by a rendezvous server.
pub(crate) async fn secure_stream(
    stream: &mut Stream,
    identity: &sign::PublicKey,
) -> ResultType<()> {
    stream.set_max_packet_length(64 * 1024);
    let frame = timeout(READ_TIMEOUT, stream.next())
        .await?
        .ok_or_else(|| anyhow!("The device closed the pairing handshake"))??;
    let message = Message::parse_from_bytes(&frame)?;
    let Some(message::Union::SignedId(signed)) = message.union else {
        bail!("The device did not provide its signed identity; plaintext connections are disabled");
    };
    let (_, peer_key, _, offered) = crate::decode_id_pk_dtls(&signed.id, identity)
        .context("Device identity changed or pairing public key is incorrect")?;
    let (asymmetric_value, symmetric_value, key) = crate::create_symmetric_key_msg(peer_key);
    let picked = tcp::kx_version_for(offered);
    let mut reply = Message::new();
    reply.set_public_key(PublicKey {
        asymmetric_value: asymmetric_value.clone(),
        symmetric_value,
        kx_version: picked,
        ..Default::default()
    });
    timeout(CONNECT_TIMEOUT, stream.send(&reply)).await??;
    stream.set_negotiated_key(
        key,
        true,
        &tcp::KxTranscript {
            initiator_pk: &asymmetric_value,
            responder_pk: &peer_key,
            advertised: offered,
            picked,
        },
    )?;
    stream.set_max_packet_length(64 * 1024 * 1024);
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn admits_lan_endpoints_and_refuses_public_or_ambiguous_targets() {
        for address in [
            "192.168.1.2",
            "10.1.2.3:21118",
            "127.0.0.1:21118",
            "[fd00::1]:21118",
            "[fc00::1]:21118",
            "[fe80::1]:21118",
            "[febf::1]:21118",
            "[::1]:21118",
        ] {
            assert!(parse_endpoint(address).is_ok(), "{address}");
        }
        for address in [
            "8.8.8.8",
            "192.168.1.2:0",
            "example.com:21118",
            "123456789",
            "0.0.0.0",
            "[fe7f::1]:21118",
            "[fec0::1]:21118",
            "[2001:4860::8888]:21118",
        ] {
            assert!(parse_endpoint(address).is_err(), "{address}");
        }
    }

    #[test]
    fn profiles_preserve_source_resolution_and_request_sixty_fps() {
        let mut config = PeerConfig::default();
        apply_profile(&mut config, "text").unwrap();
        assert_eq!(config.image_quality, "custom");
        assert_eq!(config.custom_image_quality, vec![100]);
        assert_eq!(
            config
                .options
                .get(keys::OPTION_CUSTOM_FPS)
                .map(String::as_str),
            Some("60")
        );
        apply_profile(&mut config, "game").unwrap();
        assert_eq!(config.custom_image_quality, vec![70]);
        assert!(apply_profile(&mut config, "unknown").is_err());
    }

    #[tokio::test]
    async fn refuses_a_plaintext_peer_before_sending_application_data() {
        use hbb_common::tokio::net::{TcpListener, TcpStream};
        assert!(hbb_common::sodiumoxide::init().is_ok());
        let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
        let address = listener.local_addr().unwrap();
        let host = hbb_common::tokio::spawn(async move {
            let (socket, _) = listener.accept().await.unwrap();
            let local = socket.local_addr().unwrap();
            let mut stream = Stream::from(socket, local);
            stream.send(&Message::new()).await.unwrap();
            assert!(stream.next_timeout(1000).await.is_none());
        });
        let socket = TcpStream::connect(address).await.unwrap();
        let local = socket.local_addr().unwrap();
        let mut stream = Stream::from(socket, local);
        let (identity, _) = sign::gen_keypair();
        assert!(secure_stream(&mut stream, &identity).await.is_err());
        drop(stream);
        host.await.unwrap();
    }

    #[tokio::test]
    async fn pinned_identity_establishes_an_encrypted_application_stream() {
        use hbb_common::{
            bytes::Bytes, rendezvous_proto::IdPk, sodiumoxide::crypto::box_,
            tokio::net::TcpListener,
        };
        assert!(hbb_common::sodiumoxide::init().is_ok());
        let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
        let address = listener.local_addr().unwrap();
        let (identity, signing_key) = sign::gen_keypair();
        let host = hbb_common::tokio::spawn(async move {
            let (socket, _) = listener.accept().await.unwrap();
            let local = socket.local_addr().unwrap();
            let mut stream = Stream::from(socket, local);
            let (ephemeral, secret) = box_::gen_keypair();
            let offered = tcp::KX_VERSION_LATEST;
            let payload = IdPk {
                id: "local-test-host".into(),
                pk: Bytes::from(ephemeral.0.to_vec()),
                kx_version: offered,
                ..Default::default()
            };
            let mut hello = Message::new();
            hello.set_signed_id(SignedId {
                id: sign::sign(&payload.write_to_bytes().unwrap(), &signing_key).into(),
                ..Default::default()
            });
            stream.send(&hello).await.unwrap();
            let reply = stream.next_timeout(1000).await.unwrap().unwrap();
            let reply = Message::parse_from_bytes(&reply).unwrap();
            let Some(message::Union::PublicKey(reply)) = reply.union else {
                panic!("expected the existing RustDesk key-exchange response");
            };
            let key =
                tcp::Encrypt::decode(&reply.symmetric_value, &reply.asymmetric_value, &secret)
                    .unwrap();
            stream
                .set_negotiated_key(
                    key,
                    false,
                    &tcp::KxTranscript {
                        initiator_pk: &reply.asymmetric_value,
                        responder_pk: &ephemeral.0,
                        advertised: offered,
                        picked: reply.kx_version,
                    },
                )
                .unwrap();
            assert!(stream.is_secured());
            stream
                .send_raw(b"encrypted LAN application data".to_vec())
                .await
                .unwrap();
        });
        let socket = TcpStream::connect(address).await.unwrap();
        let local = socket.local_addr().unwrap();
        let mut stream = Stream::from(socket, local);
        secure_stream(&mut stream, &identity).await.unwrap();
        assert!(stream.is_secured());
        assert_eq!(
            &stream.next_timeout(1000).await.unwrap().unwrap()[..],
            b"encrypted LAN application data"
        );
        host.await.unwrap();
    }
}
