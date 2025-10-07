import socket, threading, sys, os, gzip


def handle_client(client_socket, files_dir):
    with client_socket:
        while True:  # Persistent connection loop
            data = b""
            try:
                chunk = client_socket.recv(1024)
                if not chunk:
                    break
                data += chunk
                if b"\r\n\r\n" not in data:
                    continue
            except:
                break

            lines = data.decode(errors="ignore").split("\r\n")
            if not lines or len(lines[0].split()) < 2:
                break

            method, path, *_ = lines[0].split()
            connection_close = any(
                h.lower() == "connection: close" for h in lines if h
            )

            # detect gzip support
            accept_gzip = any(
                "accept-encoding:" in h.lower() and "gzip" in h.lower() for h in lines
            )

            def send_response(status, body="", content_type="text/plain"):
                body_bytes = body.encode()
                if accept_gzip:
                    body_bytes = gzip.compress(body_bytes)
                    encoding_header = "Content-Encoding: gzip"
                else:
                    encoding_header = ""

                headers = [
                    f"HTTP/1.1 {status}",
                    f"Content-Type: {content_type}",
                    f"Content-Length: {len(body_bytes)}",
                ]
                if encoding_header:
                    headers.append(encoding_header)
                if connection_close:
                    headers.append("Connection: close")
                headers.append("\r\n")

                header_data = "\r\n".join(headers).encode()
                client_socket.sendall(header_data + body_bytes)

            # Handle GET requests
            if method == "GET":
                if path == "/":
                    client_socket.sendall(b"HTTP/1.1 200 OK\r\n\r\n")

                elif path.startswith("/echo/"):
                    msg = path[len("/echo/") :]
                    send_response("200 OK", msg)

                elif path == "/user-agent":
                    agent = ""
                    for h in lines[1:]:
                        if h.lower().startswith("user-agent:"):
                            agent = h.split(":", 1)[1].strip()
                            break
                    send_response("200 OK", agent)

                elif path.startswith("/files/"):
                    fname = path[len("/files/") :]
                    fpath = os.path.join(files_dir, fname)
                    if os.path.isfile(fpath):
                        with open(fpath, "rb") as f:
                            content = f.read()
                        if accept_gzip:
                            content = gzip.compress(content)
                            headers = [
                                "HTTP/1.1 200 OK",
                                "Content-Type: application/octet-stream",
                                "Content-Encoding: gzip",
                                f"Content-Length: {len(content)}",
                                "\r\n",
                            ]
                        else:
                            headers = [
                                "HTTP/1.1 200 OK",
                                "Content-Type: application/octet-stream",
                                f"Content-Length: {len(content)}",
                                "\r\n",
                            ]
                        client_socket.sendall("\r\n".join(headers).encode() + content)
                    else:
                        client_socket.sendall(b"HTTP/1.1 404 Not Found\r\n\r\n")
                else:
                    client_socket.sendall(b"HTTP/1.1 404 Not Found\r\n\r\n")

            # Handle POST /files/{filename}
            elif method == "POST" and path.startswith("/files/"):
                fname = path[len("/files/") :]
                fpath = os.path.join(files_dir, fname)
                content_length = 0
                for h in lines:
                    if h.lower().startswith("content-length:"):
                        content_length = int(h.split(":")[1].strip())
                        break

                if "\r\n\r\n" in data.decode(errors="ignore"):
                    body = data.decode(errors="ignore").split("\r\n\r\n", 1)[1]
                else:
                    body = ""
                body = body[:content_length]
                with open(fpath, "w") as f:
                    f.write(body)
                client_socket.sendall(b"HTTP/1.1 201 Created\r\n\r\n")

            else:
                client_socket.sendall(b"HTTP/1.1 404 Not Found\r\n\r\n")

            # Close connection if requested
            if connection_close:
                break


def main():
    files_dir = (
        sys.argv[2] if len(sys.argv) > 2 and sys.argv[1] == "--directory" else "/tmp"
    )
    if not os.path.isdir(files_dir):
        os.makedirs(files_dir)

    server = socket.create_server(("localhost", 4221))
    print("Server running on localhost:4221")

    while True:
        client, _ = server.accept()
        threading.Thread(target=handle_client, args=(client, files_dir)).start()


if __name__ == "__main__":
    main()
