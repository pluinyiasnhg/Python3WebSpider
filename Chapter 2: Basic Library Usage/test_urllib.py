import urllib.request
import gzip

response = urllib.request.urlopen('https://python.org')
print(type(response))
print(response.status)
print(response.getheaders())
print(response.getheader('server'))


# if response.headers.get('Content-Encoding') == 'gzip':
#     data_gzip = response.read()
#     print(gzip.decompress(data_gzip).decode('utf-8'))
