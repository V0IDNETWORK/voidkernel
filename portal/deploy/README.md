# Deploy the OS portal

Target: 94.184.19.180. The Node service serves the same build at / and /os/ on port 3101. It defaults to loopback at 127.0.0.1; an explicit HOST environment variable accepts only an IPv4 or IPv6 address. Downloads stay on GitHub Releases. It serves only the built portal.

The existing voidnetwork.ir site retains its content, routes, certificate and service. Inspect its actual server setup before applying the example Nginx configuration. These templates are prepared configuration, not evidence of a completed deployment.

1. From portal/, run npm ci, npm run build, npm run check, and npm run check:server.
2. Copy only dist/, server.mjs, lib/, and public/releases.json to a new directory under /opt/voidkernel-portal/releases/. No production npm installation is needed: the server uses Node built-ins and the frontend is bundled.
3. Ensure the release directories are traversable and files readable by the systemd dynamic user. Point /opt/voidkernel-portal/current at the new release. Retain the previous release for rollback.
4. Verify Node >=22.12 at /usr/local/bin/node, the inspected server executable, or adjust the service executable path. Install the supplied systemd unit, reload systemd and start voidkernel-portal. For a standalone host reverse proxy, retain HOST=127.0.0.1 and check http://127.0.0.1:3101/healthz, /os/, and /api/releases locally before exposing it.
5. Add nginx-os-path.conf inside the current voidnetwork.ir HTTPS server block. Run nginx -t before reloading. This enables https://voidnetwork.ir/os/ using the main domain certificate.
6. For the second address, create an A record for os.voidnetwork.ir pointing to 94.184.19.180. Inspect any AAAA record too; it must point to a working IPv6 listener. Enable nginx-os.conf as an additional host, issue a certificate using the existing ACME workflow, and enable HTTPS with HTTP redirection.
7. Verify both public URLs, MIME types, CSS/JS/fonts, 3D rendering, Persian mode and the live GitHub release API. The canonical URL is https://voidnetwork.ir/os/; the subdomain remains optional until DNS and TLS are available.

Authorized SSH access and inspection of the existing server are required before these configurations can be applied. The deployment contains no private session exports, build logs, local ISO files or node_modules/.

## Existing Docker reverse proxy

The inspected main-site Nginx runs inside Docker, so its own 127.0.0.1 cannot reach a systemd service on the host. For that integration, set HOST=172.19.0.1 in the service environment and use http://172.19.0.1:3101 as the upstream inside the existing proxy container. This is the inspected private Docker bridge address; verify that it is still assigned before starting the service. Keep port 3101 off public interfaces and do not publish it through Docker. Check http://172.19.0.1:3101/healthz from the host and the proxy container before validating and reloading Nginx. The loopback-oriented Nginx snippets above are standalone templates and need this private upstream address for the existing container integration.
