"""Conservative explicit aliases for Polish top-tier club names."""
import re,unicodedata

def basic(s):
    s=str(s).casefold().replace("ł","l")
    return " ".join(re.findall(r"[a-z0-9]+",unicodedata.normalize("NFKD",s).encode("ascii","ignore").decode()))
CLUBS={
"Górnik Zabrze":["KS Gornik Zabrze"],"Korona Kielce":["Korona"],"Jagiellonia Białystok":["Jagiellonia"],"Pogoń Szczecin":["MKS Pogon Szczecin","Pogon"],"Lechia Gdańsk":["Lechia"],"GKS Katowice":["Katowice"],"Lech Poznań":["Lech Posen","Lech"],"Piast Gliwice":["Piast"],"Legia Warszawa":["Legia Warsaw","Legia Warschau","Legia"],"Stal Mielec":["FKS Stal Mielec"],"Puszcza Niepołomice":["Puszcza"],"Śląsk Wrocław":["Slask Wroclaw","Slask"],"Radomiak Radom":["Radomiak"],"Motor Lublin":["Motor"],"Raków Częstochowa":["Rakow"],"Widzew Łódź":["Widzew Lodz","Widzew Odz","Widzew"],"Zagłębie Lubin":["Zaglebie"],"Cracovia":["KS Cracovia","Cracovia Krakow","Cracovia Kraków"],"Wisła Kraków":["Wisla Krakow"],"Wisła Płock":["Wisla Plock","Wisla Pock"],"Górnik Łęczna":["GKS Gornik Leczna","Gornik Leczna","Gornik Eczna"],"GKS Bełchatów":["Belchatow","Bechatow"],"Podbeskidzie Bielsko-Biała":["TS Podbeskidzie Bielsko Biala","Podbeskidzie"],"Ruch Chorzów":[],"Zawisza Bydgoszcz":["Zawisza"],"Arka Gdynia":[],"ŁKS Łódź":["LKS Lodz","KS Odz","LKS Odz"],"Warta Poznań":["Warta Posen"],"Sandecja Nowy Sącz":["Sandecja"],"Miedź Legnica":["Miedz Legnica","Miedz"],"Termalica Nieciecza":["Bruk Bet Termalica Nieciecza","Brukt Bet Termalica Nieciecza","Nieciecza"],"Zagłębie Sosnowiec":[],"Stomil Olsztyn":[],"Wieczysta Kraków":[]}
ALIAS={basic(x):basic(c) for c,a in CLUBS.items() for x in [c,*a]}
def polish_key(name):
    return ALIAS.get(basic(name))
