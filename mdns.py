import socket
from zeroconf import Zeroconf, ServiceInfo

ip = "192.168.43.133"

info = ServiceInfo(
    type_="_http._tcp.local.",
    name="Reversi._http._tcp.local.",
    addresses=[socket.inet_aton(ip)],
    port=8000,
    server="reversi.local."
)

zc = Zeroconf(interfaces=[ip])
zc.register_service(info)

print("服务已启动：http://reversi.local:8000")

try:
    input("按回车停止 mDNS 服务\n")
finally:
    zc.unregister_service(info)
    zc.close()