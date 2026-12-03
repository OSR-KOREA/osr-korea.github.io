import json,ssl,socket,urllib.request,urllib.parse,sys
expected={'185.199.108.153','185.199.109.153','185.199.110.153','185.199.111.153'}
errors=[]
for name,kind in [('osr.co.kr','A'),('www.osr.co.kr','CNAME')]:
    for provider in ['https://dns.google/resolve?','https://cloudflare-dns.com/dns-query?']:
        try:
            req=urllib.request.Request(provider+urllib.parse.urlencode({'name':name,'type':kind}),headers={'Accept':'application/dns-json','User-Agent':'OSR read-only QA'})
            with urllib.request.urlopen(req,timeout=15) as res: data=json.load(res)
            values={x['data'].rstrip('.') for x in data.get('Answer',[]) if x['type']==(1 if kind=='A' else 5)}
            ok=data.get('Status')==0 and values==(expected if kind=='A' else {'osr-korea.github.io'})
            print(provider,name,kind,sorted(values),'PASS' if ok else 'MISMATCH',flush=True)
            if not ok: errors.append(provider+' '+name+' DNS mismatch')
        except Exception as e: print('UNVERIFIED',provider,name,type(e).__name__,str(e));errors.append('DNS unverified '+name)
for name in ['osr.co.kr','www.osr.co.kr','osr-korea.github.io']:
    try:
        with socket.create_connection((name,443),timeout=15) as sock:
            with ssl.create_default_context().wrap_socket(sock,server_hostname=name) as tls: print('TLS',name,tls.getpeercert().get('notAfter'),tls.version())
        for scheme in ['http','https']:
            with urllib.request.urlopen(urllib.request.Request(scheme+'://'+name+'/',headers={'User-Agent':'OSR read-only QA'}),timeout=20) as r:
                raw=r.read(500000).decode('utf-8',errors='replace');end=r.geturl();valid=r.status==200 and urllib.parse.urlsplit(end).scheme=='https' and urllib.parse.urlsplit(end).hostname=='osr.co.kr' and '한국아웃도어안전연구소' in raw
                print('HTTP',scheme,name,r.status,end,'OSR canonical content' if valid else 'MISMATCH',flush=True)
                if not valid: errors.append('HTTP/content/redirect mismatch '+scheme+' '+name)
    except Exception as e: print('UNVERIFIED',name,type(e).__name__,str(e));errors.append('HTTPS unverified '+name)
print('Domain diagnostics:', 'PASS' if not errors else 'UNRESOLVED / MISMATCH',errors)
sys.exit(bool(errors))
