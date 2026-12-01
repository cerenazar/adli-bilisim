# Tor SOCKS vekil sunucusu. Oltalama sayfaları Türkiye'de ISS düzeyinde engellendiği için
# tarayıcı trafiği yurt dışı çıkışlı Tor üzerinden gönderilir.
# Derleme: docker build -t adli-oltalama-tor crawler/tor/
FROM debian:stable-slim
RUN apt-get update && apt-get install -y --no-install-recommends tor ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY torrc /etc/tor/torrc
USER debian-tor
CMD ["tor", "-f", "/etc/tor/torrc"]
