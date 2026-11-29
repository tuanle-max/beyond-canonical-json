FROM golang@sha256:60deed95d3888cc5e4d9ff8a10c54e5edc008c6ae3fba6187be6fb592e19e8c0
WORKDIR /w/inputs/go
COPY . /w
RUN go build -o /w/boo_v24_linux .
ENTRYPOINT ["sh", "/w/run_all.sh"]
