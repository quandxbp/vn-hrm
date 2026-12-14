"""Fixed-destination TCP relay for the dev105 loopback preview, including WebSockets.

The Odoo and PostgreSQL containers stay on an internal Docker network. This
container has no application configuration, credentials or data volume.
"""
import selectors
import socket
import socketserver


class Relay(socketserver.BaseRequestHandler):
    def handle(self):
        try:
            with socket.create_connection(('web', 8069), timeout=10) as upstream:
                upstream.settimeout(None)
                with selectors.DefaultSelector() as events:
                    events.register(self.request, selectors.EVENT_READ, upstream)
                    events.register(upstream, selectors.EVENT_READ, self.request)
                    while True:
                        for key, _ in events.select():
                            data = key.fileobj.recv(65536)
                            if not data:
                                return
                            key.data.sendall(data)
        except (ConnectionError, OSError):
            return


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == '__main__':
    with Server(('0.0.0.0', 8069), Relay) as server:
        server.serve_forever()
