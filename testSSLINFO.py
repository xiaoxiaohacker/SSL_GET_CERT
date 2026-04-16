import ssl
import socket
import pprint

hostname = 'www.nczy.edu.cn'
c = ssl.create_default_context()
s = c.wrap_socket(socket.socket(), server_hostname=hostname)
s.connect((hostname, 443))
cert = s.getpeercert()
# pprint.pprint(cert)
print(cert.get('issuer'))
print(cert.get('subject'))
print(cert.get('notBefore'))
print(cert.get('notAfter'))
