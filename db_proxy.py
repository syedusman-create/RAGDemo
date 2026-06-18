import socket
import threading
import sys

def handle_client(client_socket):
    try:
        # Connect to Supabase IPv6 address
        remote_socket = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
        remote_socket.connect(('db.wrquzqeeaihudemcluaw.supabase.co', 5432))
    except Exception as e:
        print(f"Error connecting to Supabase: {e}")
        client_socket.close()
        return

    def forward(src, dst):
        try:
            while True:
                data = src.recv(4096)
                if not data:
                    break
                dst.sendall(data)
        except Exception:
            pass
        finally:
            src.close()
            dst.close()

    threading.Thread(target=forward, args=(client_socket, remote_socket), daemon=True).start()
    threading.Thread(target=forward, args=(remote_socket, client_socket), daemon=True).start()

def main():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        server.bind(('0.0.0.0', 5433))
    except Exception as e:
        print(f"Failed to bind proxy to port 5433: {e}")
        sys.exit(1)
    server.listen(100)
    print("Proxy listening on 0.0.0.0:5433...")
    while True:
        try:
            client_socket, addr = server.accept()
            handle_client(client_socket)
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Error accepting connection: {e}")

if __name__ == '__main__':
    main()
