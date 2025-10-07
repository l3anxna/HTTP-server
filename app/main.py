import socket
import re
import threading
import argparse
import os


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--directory", dest="directory", default="/tmp")
    args = parser.parse_args()

    server_socket = socket.create_server(("localhost", 4221), reuse_port=True)

    while True:
        client_socket, client_address = server_socket.accept()

        def handle_client(client_socket):
            data = b""
            while True:
                chunk = client_socket.recv(1024)
                if not chunk:
                    break
                data += chunk
                if b"\r\n\r\n" in data:
                    try:
                        headers_part = data.split(b"\r\n\r\n", 1)[0].decode()
                        content_length = 0
                        for line in headers_part.split("\r\n"):
                            if line.lower().startswith("content-length:"):
                                content_length = int(line.split(":")[1].strip())
                                break
                        if len(data.split(b"\r\n\r\n", 1)[1]) >= content_length:
                            break
                    except:
                        break

            if not data:
                client_socket.close()
                return

            request_text = data.decode(errors="ignore")
            request_line = request_text.split("\r\n")[0]

            if request_line.startswith("GET /user-agent HTTP/1.1"):
                user_agent = ""
                for line in request_text.splitlines():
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

            elif re.match(r"GET /echo/([^ ]*) HTTP/1.1", request_line):
                match = re.match(r"GET /echo/([^ ]*) HTTP/1.1", request_line)
                body = match.group(1)
                response = (
                    f"HTTP/1.1 200 OK\r\n"
                    f"Content-Type: text/plain\r\n"
                    f"Content-Length: {len(body)}\r\n\r\n"
                    f"{body}"
                ).encode()

            elif re.match(r"GET /files/([^ ]*) HTTP/1.1", request_line):
                match = re.match(r"GET /files/([^ ]*) HTTP/1.1", request_line)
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

            elif re.match(r"POST /files/([^ ]*) HTTP/1.1", request_line):
                match = re.match(r"POST /files/([^ ]*) HTTP/1.1", request_line)
                filename = match.group(1)
                filepath = os.path.join(args.directory, filename)

                headers, body = data.split(b"\r\n\r\n", 1)
                content_length = 0
                for line in headers.decode().split("\r\n"):
                    if line.lower().startswith("content-length:"):
                        content_length = int(line.split(":")[1].strip())
                        break

                while len(body) < content_length:
                    body += client_socket.recv(1024)

                with open(filepath, "wb") as f:
                    f.write(body[:content_length])

                response = b"HTTP/1.1 201 Created\r\n\r\n"

            elif request_line.startswith("GET / HTTP/1.1"):
                response = b"HTTP/1.1 200 OK\r\n\r\n"

            else:
                response = b"HTTP/1.1 404 Not Found\r\n\r\n"

            client_socket.sendall(response)
            client_socket.close()

        threading.Thread(target=handle_client, args=(client_socket,)).start()


if __name__ == "__main__":
    main()
