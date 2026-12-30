#!/usr/bin/env python3
# Lab 5 - HTTP Web Proxy Server
# Nyi Sett - 6705140078

from socket import *
import hashlib
import os
import sys

if len(sys.argv) <= 1:
    print('Usage : "python ProxyServer.py server_ip"')
    sys.exit(2)

PORT = 8888
CACHE_DIR = "cache"

# STEP 1 - Create the listening socket
tcpSerSock = socket(AF_INET, SOCK_STREAM)
# TODO 1: Allow quick restart
tcpSerSock.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)
# TODO 2: Bind to the specified address and port
tcpSerSock.bind((sys.argv[1], PORT))
# TODO 3: Listen for connections
tcpSerSock.listen(5)

print("Proxy server starting on port", PORT)


def cache_path(url):
    # Use a unique, filesystem-safe filename for each URL.
    safe = hashlib.sha256(url.encode("utf-8")).hexdigest()
    return os.path.join(CACHE_DIR, safe)


def send_error(sock, status, message):
    body = message.encode("utf-8")
    header = (
        f"HTTP/1.0 {status}\r\n"
        "Content-Type: text/plain; charset=utf-8\r\n"
        f"Content-Length: {len(body)}\r\n"
        "Connection: close\r\n\r\n"
    )
    sock.sendall(header.encode("ascii") + body)


try:
    while True:
        print("Ready to serve...")
        tcpCliSock, addr = tcpSerSock.accept()
        print("Received a connection from:", addr)

        try:
            # STEP 2 - Receive client request
            # TODO 4: Receive and decode the request.
            tcpCliSock.settimeout(10)
            message = tcpCliSock.recv(4096).decode("utf-8", "ignore")
            if not message:
                continue

            first_line = message.splitlines()[0]
            print(first_line)
            parts = first_line.split()
            if len(parts) != 3:
                send_error(tcpCliSock, "400 Bad Request", "Invalid request.")
                continue
            if parts[0] != "GET":
                send_error(tcpCliSock, "405 Method Not Allowed",
                           "This proxy only supports HTTP GET.")
                continue

            # STEP 3 - Extract URL
            target = parts[1]
            if target.startswith("http://"):
                target = target[len("http://"):]
            elif target.startswith("https://"):
                send_error(tcpCliSock, "400 Bad Request",
                           "HTTPS is not supported.")
                continue
            target = target.lstrip("/")
            hostn, slash, remainder = target.partition("/")
            path = "/" + remainder if slash else "/"

            # STEP 4 - Determine host and port
            host_only = hostn
            port = 80
            # TODO 5: Split optional port number from host.
            if ":" in hostn:
                host_only, port_str = hostn.split(":", 1)
                port = int(port_str)
            if not host_only or not 1 <= port <= 65535:
                raise ValueError("Invalid host or port")

            filetouse = cache_path(target)
            print(filetouse)

            # STEP 5 - Read from cache
            try:
                # TODO 6: Open cached file in binary mode.
                with open(filetouse, "rb") as f:
                    # TODO 7: Read cached response.
                    outputdata = f.read()
            except FileNotFoundError:
                # STEP 6 - Create connection to origin server
                print("Cache miss:", hostn)
                # TODO 9: Create TCP socket.
                with socket(AF_INET, SOCK_STREAM) as c:
                    # TODO 10: Set timeout.
                    c.settimeout(10)
                    # TODO 11: Connect to origin.
                    c.connect((host_only, port))

                    # STEP 7 - Send HTTP GET request
                    request = (
                        "GET " + path + " HTTP/1.0\r\n"
                        "Host: " + hostn + "\r\n"
                        "Connection: close\r\n\r\n"
                    )
                    # TODO 12: Send request.
                    c.sendall(request.encode("utf-8"))

                    # STEP 8 - Receive response
                    buffer = b""
                    # TODO 13: Receive all data, including binary objects.
                    while True:
                        data = c.recv(4096)
                        if not data:
                            break
                        buffer += data

                if not buffer:
                    raise OSError("Empty origin response")

                # STEP 9 - Return response to client
                # TODO 14: Send response, including the original HTTP headers.
                tcpCliSock.sendall(buffer)

                # STEP 10 - Cache successful responses
                status_line = buffer.split(b"\r\n", 1)[0]
                if b" 200 " in status_line:
                    os.makedirs(CACHE_DIR, exist_ok=True)
                    # TODO 15: Save complete response to disk.
                    with open(filetouse, "wb") as tmpFile:
                        tmpFile.write(buffer)
                    print("Saved to cache")
                else:
                    print("Not cached:", status_line.decode("utf-8", "ignore"))
            else:
                # TODO 8: Send cached response to client.
                tcpCliSock.sendall(outputdata)
                print("Read from cache")

        except (OSError, ValueError) as e:
            print("Illegal request:", e)
            # STEP 11 - Error page
            # TODO 16: Send simple 404 response.
            try:
                send_error(tcpCliSock, "404 Not Found",
                           "The requested page could not be retrieved.")
            except OSError:
                pass
        finally:
            tcpCliSock.close()

except KeyboardInterrupt:
    print("\nProxy server stopped.")
finally:
    tcpSerSock.close()
