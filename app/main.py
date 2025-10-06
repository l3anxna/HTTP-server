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
            def extract_path(request):
                try:
                    return request.split(" ")[1]
                except IndexError:
                    return None

            request = client_socket.recv(1024).decode()
            path = extract_path(request)

            if request.startswith("GET /user-agent HTTP/1.1"):
                user_agent = None
                for line in request.splitlines():
                    if line.startswith("User-Agent: "):
                        user_agent = line[12:]
                        break
                if user_agent:
                    body = user_agent
                    response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: {len(body)}\r\n\r\n{body}".encode()
                else:
                    response = "HTTP/1.1 400 Bad Request\r\n\r\n".encode()
            elif re.match(r"GET /echo/([^ ]*) HTTP/1.1", request):
                match = re.match(r"GET /echo/([^ ]*) HTTP/1.1", request)
                body = match.group(1)
                response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: {len(body)}\r\n\r\n{body}".encode()
            elif re.match(r"GET /files/([^ ]*) HTTP/1.1", request):
                match = re.match(r"GET /files/([^ ]*) HTTP/1.1", request)
                filename = match.group(1)
                filepath = os.path.join(args.directory, filename)
                try:
                    with open(filepath, 'rb') as f:
                        body = f.read()
                    response = f"HTTP/1.1 200 OK\r\nContent-Type: application/octet-stream\r\nContent-Length: {len(body)}\r\n\r\n".encode() + body
                except FileNotFoundError:
                    response = "HTTP/1.1 404 Not Found\r\n\r\n".encode()
                except Exception as e:
                    print(f"Error reading file: {e}")
                    response = "HTTP/1.1 500 Internal Server Error\r\n\r\n".encode()
            elif request.startswith("GET / HTTP/1.1"):
                response = "HTTP/1.1 200 OK\r\n\r\n".encode()
            else:
                response = "HTTP/1.1 404 Not Found\r\n\r\n".encode()
            client_socket.sendall(response)
            client_socket.close()
        
        client_thread = threading.Thread(target=handle_client, args=(client_socket,))
        client_thread.start()

if __name__ == "__main__":
    main()