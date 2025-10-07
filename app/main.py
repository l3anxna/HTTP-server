import socket
import re
import threading
import argparse
import os


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", dest="directory", required=True)
    args = parser.parse_args()

    server_socket = socket.create_server(("localhost", 4221), reuse_port=True)

    while True:
        client_socket, client_address = server_socket.accept()

        def handle_client(client_socket):
            request = client_socket.recv(1024).decode()
            if not request:
                client_socket.close()
                return

            if request.startswith("GET /user-agent HTTP/1.1"):
                # extract user-agent
                user_agent = ""
                for line in request.splitlines():
                    if line.lower().startswith("user-agent:"):
                        user_agent = line.split(":", 1)[1].strip()
                        break
                body = user_agent
                response = (
                    f"HTTP/1.1 200 OK\r\n"
                    f"Content-Type: text/plain\r\n"
                    f"Content-Length: {len(body)}\r\n\r\n"
                    f"{body}"
                ).encode()

            elif re.match(r"GET /echo/([^ ]*) HTTP/1.1", request):
                match = re.match(r"GET /echo/([^ ]*) HTTP/1.1", request)
                body = match.group(1)
                response = (
                    f"HTTP/1.1 200 OK\r\n"
                    f"Content-Type: text/plain\r\n"
                    f"Content-Length: {len(body)}\r\n\r\n"
                    f"{body}"
                ).encode()

            elif re.match(r"GET /files/([^ ]*) HTTP/1.1", request):
                match = re.match(r"GET /files/([^ ]*) HTTP/1.1", request)
                filename = match.group(1)
                filepath = os.path.join(args.directory, filename)

                if os.path.isfile(filepath):
                    with open(filepath, "rb") as f:
                        body = f.read()
                    header = (
                        f"HTTP/1.1 200 OK\r\n"
                        f"Content-Type: application/octet-stream\r\n"
                        f"Content-Length: {len(body)}\r\n\r\n"
                    )
                    response = header.encode() + body
                else:
                    response = b"HTTP/1.1 404 Not Found\r\n\r\n"

            elif request.startswith("GET / HTTP/1.1"):
                response = b"HTTP/1.1 200 OK\r\n\r\n"

            else:
                response = b"HTTP/1.1 404 Not Found\r\n\r\n"

            client_socket.sendall(response)
            client_socket.close()

        client_thread = threading.Thread(target=handle_client, args=(client_socket,))
        client_thread.start()


if __name__ == "__main__":
    main()
