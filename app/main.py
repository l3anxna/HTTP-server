import socket  # noqa: F401

def main():

    server_socket = socket.create_server(("localhost", 4221), reuse_port=True)
    client_socket, client_address = server_socket.accept() # wait for client
    request = client_socket.recv(1024).decode()
    if request.startswith("GET / HTTP/1.1"):
        response = "HTTP/1.1 200 OK\r\n\r\n"
    else:
        response = "HTTP/1.1 404 Not Found\r\n\r\n"
    client_socket.sendall(response.encode())
    client_socket.close()
    server_socket.close()

if __name__ == "__main__":
    main()