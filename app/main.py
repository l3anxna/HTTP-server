import socket
import re
import threading
import argparse
import os
from urllib.parse import unquote

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", dest="directory", required=True)
    args = parser.parse_args()

    server_socket = socket.create_server(("localhost", 4221), reuse_port=True)

    while True:
        client_socket, client_address = server_socket.accept()

        def handle_client(client_socket):
            try:
                request = client_socket.recv(1024).decode()
                if not request:
                    client_socket.close()
                    return

                if re.match(r"GET /files/([^ ]+) HTTP/1.1", request):
                    match = re.match(r"GET /files/([^ ]+) HTTP/1.1", request)
                    filename = unquote(match.group(1))
                    filepath = os.path.join(args.directory, filename)

                    # Prevent directory traversal
                    if not os.path.abspath(filepath).startswith(os.path.abspath(args.directory)):
                        response = "HTTP/1.1 403 Forbidden\r\n\r\n".encode()
                    elif os.path.exists(filepath):
                        with open(filepath, 'rb') as f:
                            body = f.read()
                        response_headers = (
                            "HTTP/1.1 200 OK\r\n"
                            "Content-Type: application/octet-stream\r\n"
                            f"Content-Length: {len(body)}\r\n"
                            "\r\n"
                        )
                        response = response_headers.encode() + body
                    else:
                        response = "HTTP/1.1 404 Not Found\r\n\r\n".encode()

                elif request.startswith("GET /user-agent HTTP/1.1"):
                    user_agent = None
                    for line in request.splitlines():
                        if line.startswith("User-Agent: "):
                            user_agent = line[12:]
                            break
                    if user_agent:
                        body = user_agent
                        response = (
                            f"HTTP/1.1 200 OK\r\n"
                            f"Content-Type: text/plain\r\n"
                            f"Content-Length: {len(body)}\r\n"
                            f"\r\n{body}"
                        ).encode()
                    else:
                        response = "HTTP/1.1 400 Bad Request\r\n\r\n".encode()

                elif re.match(r"GET /echo/([^ ]*) HTTP/1.1", request):
                    match = re.match(r"GET /echo/([^ ]*) HTTP/1.1", request)
                    body = match.group(1)
                    response = (
                        f"HTTP/1.1 200 OK\r\n"
                        f"Content-Type: text/plain\r\n"
                        f"Content-Length: {len(body)}\r\n"
                        f"\r\n{body}"
                    ).encode()

                elif request.startswith("GET / HTTP/1.1"):
                    response = "HTTP/1.1 200 OK\r\n\r\n".encode()
                else:
                    response = "HTTP/1.1 404 Not Found\r\n\r\n".encode()

                client_socket.sendall(response)

            except Exception as e:
                print(f"Error: {e}")
            finally:
                client_socket.close()

        threading.Thread(target=handle_client, args=(client_socket,)).start()

if __name__ == "__main__":
    main()
