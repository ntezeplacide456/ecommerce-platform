FROM golang:alpine AS builder

RUN go install github.com/minio/mc@latest

FROM alpine:latest

RUN apk add --no-cache ca-certificates

COPY --from=builder /go/bin/mc /usr/local/bin/mc

ENTRYPOINT ["mc"]
