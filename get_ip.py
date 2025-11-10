import socket

print("=== OPC UA Server Connection Information ===\n")

# Get hostname
hostname = socket.gethostname()
print(f"Hostname: {hostname}")

# Get IP address
try:
    ip_address = socket.gethostbyname(hostname)
    print(f"IP Address: {ip_address}")
except:
    print("IP Address: Could not determine")

# Get all network interfaces
print("\nAll network addresses:")
try:
    addrs = socket.getaddrinfo(hostname, None)
    seen = set()
    for addr in addrs:
        ip = addr[4][0]
        if ip not in seen and not ip.startswith('fe80'):  # Skip link-local IPv6
            seen.add(ip)
            print(f"  - {ip}")
except:
    pass

print("\n=== Try these endpoints in your B&R PLC: ===")
print(f"1. opc.tcp://localhost:4840/freeopcua/server/")
print(f"2. opc.tcp://127.0.0.1:4840/freeopcua/server/")
print(f"3. opc.tcp://{hostname}:4840/freeopcua/server/")
try:
    ip = socket.gethostbyname(hostname)
    print(f"4. opc.tcp://{ip}:4840/freeopcua/server/")
except:
    pass

