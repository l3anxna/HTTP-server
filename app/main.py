import socket
import re
import threading

def main():

    server_socket = socket.create_server(("localhost", 4221), reuse_port=True)
    while True:
        client_socket, client_address = server_socket.accept()

        def handle_client(client_socket):
            request = client_socket.recv(1024).decode()

            if request.startswith("GET /user-agent HTTP/1.1"):
                user_agent = None
                for line in request.splitlines():
                    if line.startswith("User-Agent: "):
                        user_agent = line[12:]
                        break
                if user_agent:
                    body = user_agent
                    response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: {len(body)}\r\n\r\n{body}"
                else:
                    response = "HTTP/1.1 400 Bad Request\r\n\r\n"
            elif re.match(r"GET /echo/([^ ]*) HTTP/1.1", request):
                match = re.match(r"GET /echo/([^ ]*) HTTP/1.1", request)
                body = match.group(1)
                response = f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: {len(body)}\r\n\r\n{body}"
            elif request.startswith("GET / HTTP/1.1"):
                response = "HTTP/1.1 200 OK\r\n\r\n"
            else:
                response = "HTTP/1.1 404 Not Found\r\n\r\n"
            client_socket.sendall(response.encode())
            client_socket.close()
        
        client_thread = threading.Thread(target=handle_client, args=(client_socket,))
        client_thread.start()

if __name__ == "__main__":
    main()