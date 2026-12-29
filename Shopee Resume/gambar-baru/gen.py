import subprocess, pathlib
H=pathlib.Path(__file__).resolve().parent
CSS="""*{box-sizing:border-box;margin:0;padding:0}body{width:1080px;height:1080px;overflow:hidden;font-family:'Segoe UI','Segoe UI Emoji';color:#0c1b3a}
.k{font-family:'Arial Black'}.pg{width:1080px;height:1080px;padding:44px 50px;position:relative;display:flex;flex-direction:column}
.logo{font-family:'Arial Black';font-size:30px;text-align:center}.logo b{background:#d9101f;color:#fff;padding:0 12px;border-radius:8px;margin-left:6px}
.ttl{text-align:center;font-family:'Arial Black';line-height:1.08}
.card{background:#fff;border-radius:28px;box-shadow:0 8px 24px #0002;padding:26px 32px}
.pink{background:linear-gradient(135deg,#fff0f4,#ffdbe6)}.bar{display:inline-block;background:#d6005c;color:#fff;border-radius:18px;padding:8px 34px}
.li{display:flex;gap:16px;align-items:center;font-size:29px;font-weight:600;line-height:1.25;padding:7px 0}.ck{flex:none;width:36px;height:36px;border-radius:9px;background:#1fa845;color:#fff;font-size:25px;display:flex;align-items:center;justify-content:center;font-weight:800}
.n{flex:none;width:68px;height:68px;border-radius:50%;background:#d6005c;color:#fff;font:34px 'Arial Black';display:flex;align-items:center;justify-content:center}"""
LOGO='<div class="logo">SENANG<b>GILA</b></div>'
li=lambda *a:''.join(f'<div class="li"><span class="ck">✓</span><span>{x}</span></div>' for x in a)
def cv(photo,rot,left):
    ph='<div style="width:84px;height:84px;border-radius:50%;background:#ffd21a;overflow:hidden;position:relative;flex:none"><div style="position:absolute;left:27px;top:14px;width:30px;height:30px;border-radius:50%;background:#0c1b3a"></div><div style="position:absolute;left:14px;top:50px;width:56px;height:60px;border-radius:50%;background:#0c1b3a"></div></div>' if photo else ''
    ln=lambda w:f'<div style="height:8px;border-radius:4px;background:#c3cad8;margin:9px 0;width:{w}%"></div>'
    sec=lambda t:f'<div style="background:#14418b;color:#fff;font-weight:700;font-size:16px;padding:3px 12px;margin-top:14px;border-radius:4px">{t}</div>'+ln(95)+ln(82)+ln(89)
    return f'<div style="position:absolute;left:{left}px;top:0;width:300px;height:400px;background:#fff;border-radius:10px;box-shadow:0 10px 26px #0005;padding:20px;transform:rotate({rot}deg)"><div style="display:flex;gap:14px;align-items:center;height:84px">{ph}<div><div class="k" style="font-size:21px;line-height:1.1">NAMA ANDA</div><div style="font-size:16px;color:#14418b;font-weight:700">Jawatan Sasaran</div></div></div>{sec("PENGALAMAN")}{sec("KEMAHIRAN")}{sec("PENDIDIKAN")}</div>'
P={}
P['1-gambar-utama']=f'''<div class="pg" style="background:linear-gradient(160deg,#ffd91f,#ffb400)">{LOGO}
<div class="ttl" style="font-size:66px;margin-top:8px">SERVIS BUAT</div><div class="ttl" style="font-size:150px;color:#fff;-webkit-text-stroke:14px #0c1b3a;paint-order:stroke fill;line-height:1">RESUME</div>
<div style="text-align:center;margin-top:12px"><span class="bar k" style="font-size:36px">ATS FRIENDLY &amp; PROFESIONAL</span></div>
<div style="display:flex;gap:34px;margin-top:38px;flex:1"><div style="position:relative;width:500px">{cv(False,-6,20)}{cv(True,5,190)}</div>
<div class="card" style="flex:1;height:410px;padding:22px 26px"><div class="k" style="font-size:29px;margin-bottom:8px">APA YANG AWAK DAPAT</div>{li('Resume disusun semula dengan kemas','Ikut jawatan yang awak mohon','Kata kunci sesuai untuk ATS','Fail PDF')}</div></div>
<div style="display:flex;gap:26px"><div class="k" style="flex:1;background:#0c1b3a;color:#fff;border-radius:24px;padding:20px;text-align:center;font-size:33px;line-height:1.2">ATS<br><span style="color:#ffd21a">BERGAMBAR</span></div><div class="k" style="flex:1;background:#0c1b3a;color:#fff;border-radius:24px;padding:20px;text-align:center;font-size:33px;line-height:1.2">ATS<br><span style="color:#ffd21a">TANPA GAMBAR</span></div></div></div>'''
st=[('Pilih pakej','ATS Bergambar atau ATS Tanpa Gambar'),('Buat pesanan di Shopee','Bayar terus melalui Shopee'),('PM kami di Shopee Chat','Beritahu jawatan yang awak nak mohon'),('Hantar maklumat awak','Pendidikan, pengalaman dan kemahiran, atau resume lama'),('Kami sediakan resume','Tempoh siap dibincang bersama awak'),('Terima resume dalam PDF','Semak dan minta pembetulan kecil jika perlu')]
P['2-cara-tempah']=f'''<div class="pg pink">{LOGO}<div class="ttl" style="font-size:58px;margin:10px 0 24px"><span class="bar">CARA TEMPAH RESUME</span></div>
<div style="flex:1;display:flex;flex-direction:column;justify-content:space-between">{''.join(f'<div class="card" style="display:flex;gap:26px;align-items:center;padding:17px 28px"><span class="n">{i+1}</span><div><div class="k" style="font-size:32px;line-height:1.2">{a}</div><div style="font-size:27px;font-weight:600;color:#44506b">{b}</div></div></div>' for i,(a,b) in enumerate(st))}</div>
<div class="k" style="text-align:center;font-size:29px;color:#d6005c;margin-top:22px">Ada soalan? PM dulu sebelum order</div></div>'''
sec=lambda t,*a:f'<div class="card" style="padding:22px 32px"><div class="k" style="font-size:33px;color:#d6005c;margin-bottom:6px">{t}</div>{li(*a)}</div>'
P['3-maklumat-penting']=f'''<div class="pg pink">{LOGO}<div class="ttl" style="font-size:58px;margin:10px 0 24px"><span class="bar">MAKLUMAT PENTING</span></div>
<div style="flex:1;display:flex;flex-direction:column;justify-content:space-between">{sec('APA YANG AWAK DAPAT','Resume format ATS dalam PDF','Fail Word boleh diminta','Produk digital, tiada penghantaran barang')}
{sec('SESUAI UNTUK','Lepasan SPM, STPM, universiti dan fresh graduate','Praktikal, internship dan latihan industri','Kerja kerajaan, swasta dan part time','Yang belum ada pengalaman kerja')}
{sec('TEMPOH SIAP','Dibincang dalam Shopee Chat selepas order','Kami mula selepas maklumat awak lengkap')}</div></div>'''
P['4-semak-resume']=f'''<div class="pg" style="background:linear-gradient(160deg,#14418b,#0c1b3a);align-items:center">
<div class="logo" style="color:#fff">SENANG<b>GILA</b></div><div class="ttl" style="font-size:128px;color:#ffd21a;margin-top:22px">SEMAK<br>RESUME</div>
<div class="bar k" style="font-size:38px;margin:24px 0 34px">SEMAKAN SAHAJA</div>
<div class="card" style="width:100%;padding:32px 40px"><div style="zoom:1.3">{li('Hantar resume sedia ada awak','Kami semak susunan dan kata kunci','Dapat 3 hingga 5 cadangan pembaikan')}</div></div>
<div class="k" style="margin-top:auto;color:#fff;font-size:31px;text-align:center;line-height:1.35">Tidak termasuk tulis atau buat semula resume</div></div>'''
for n,b in P.items():
    f=H/f'{n}.html'; f.write_text(f'<!doctype html><meta charset=utf-8><style>{CSS}</style><body>{b}',encoding='utf-8')
    subprocess.run([r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe','--headless=new','--disable-gpu','--hide-scrollbars','--window-size=1080,1080',f'--screenshot={H/(n+".png")}',f.as_uri()],capture_output=True,timeout=60)
    f.unlink()
