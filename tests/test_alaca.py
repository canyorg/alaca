import sys,os,json,tempfile
sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parent.parent))
from datetime import date
from pathlib import Path
import alaca as u
T=date(2026,12,26) # cumartesi
c=lambda s,**k:u.cozumle(s,T,**k)
def eq(s,title,**f):
    r=c(s); f={k:(date(*v) if k=='date' else v) for k,v in f.items()}
    assert r==(title,f),(s,r); print('ok',s)
eq("Yarın 15:30 dişçi #sağlık","dişçi",date=(2026,12,27),time="15:30",tag="sağlık")
eq("YARIN İŞ görüşmesi !","İŞ görüşmesi",date=(2026,12,27),important=True)
eq("cuma günü kira","kira",date=(2027,1,1))
eq("3 ocak doğum günü","doğum günü",date=(2027,1,3))
eq("haftaya salı ders","ders",date=(2026,12,29))
eq("her pazartesi 9:00 spor","spor",date=(2026,12,28),time="09:00",repeat="weekly")
eq("saat 9'da ara","ara",date=(2026,12,26),time="09:00")
eq("saat 15.30 toplantı","toplantı",date=(2026,12,26),time="15:30")
eq("5 gün sonra fatura","fatura",date=(2026,12,31))
eq("pazara git","pazara git")
eq("28.12 sınav","sınav",date=(2026,12,28))
eq("28.12.2026 sınav","sınav",date=(2026,12,28))
eq("sürüm 2.0.1 yayınla","sürüm 2.0.1 yayınla")
eq("her gün su iç","su iç",date=(2026,12,26),repeat="daily")
eq("Wow!! süt al","Wow!! süt al")
eq("öbür gün ekmek","ekmek",date=(2026,12,28))
eq("saatini tamir et","saatini tamir et")
eq("31 şubat x","31 şubat x")
print(c("pazar alışverişi",ignore={"date"}))
p=Path(tempfile.mkdtemp())/'t.json'; s=u.Store(p)
t=u.Task("a",date=date.today().isoformat(),repeat="daily"); s.tasks.append(t)
s.set_done(t,True); assert len(s.tasks)==2 and s.tasks[1].day>date.today()
s=u.Store(p); t=s.tasks[0]; s.set_done(t,False); assert len(s.tasks)==1
t.date="2026-01-31";t.repeat="monthly";s.set_done(t,True);print("aylık",s.tasks[1].date)
p.write_text("{bozuk"); s=u.Store(p); assert s.recovered; print(os.listdir(p.parent))
from datetime import datetime
import time
N=datetime(2026,12,26,13,40)
for txt,sec in (("40",2400),("40 dk",2400),("1 saat 20 dk",4800),("2 saat",7200),("17:30",13800),
                ("13:00",84000),("25:10",None),("",None),("abc",None),("0",None)):
    assert u.sure_coz(txt,N)==sec,(txt,u.sure_coz(txt,N))
t=u.Task("x"); t.start_timer(900); assert t.warning()==0
t.timer_end=time.time()+590; assert t.warning()==10; t.timer_warned=10; assert t.warning()==0
t.timer_end=time.time()+290; assert t.warning()==5; t.timer_warned=5; assert t.warning()==0
t.start_timer(600); assert t.warning()==0; t.timer_end=time.time()+299; assert t.warning()==5
t.start_timer(300); assert t.warning()==0
t.pause_timer(); assert not t.timer_end and 299<t.remaining<=300; t.resume_timer(); assert t.timer_end
assert u.sure_yaz(4799.2)=="1:20:00" and u.sure_yaz(59)=="00:59"
print("sayaç tamam")
