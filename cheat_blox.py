import asyncio
import json
import sys
import aiohttp
import discord


class CheatBloxPanel:
    def __init__(self):
        self.token = ""
        self.client = None
        self.api_base = "https://discord.com/api/v9"

    def temizle(self):
        print("\033[2J\033[H", end="")

    def menu_yazdir(self):
        self.temizle()
        bagli = bool(self.client and self.client.is_ready())
        durum = f"BAGLI ({self.client.user})" if bagli else "BAGLI DEGIL"
        print("==========================================")
        print("        CHEAT BLOX // TURKCE PANEL        ")
        print("==========================================")
        print(f"Hesap Durumu : {durum}")
        print("------------------------------------------")
        print("[1] Discord Token Gir ve Baglan")
        print("[2] Orbs Gorevine Katil (Enroll)")
        print("[3] Aktif Orbs / Gorevleri Listele")
        print("[4] Gorev Ilerleme / Heartbeat Gonder")
        print("[5] Sunucu Kanallarini Klonla")
        print("[0] Cikis")
        print("==========================================")

    def basliklar(self):
        return {
            "Authorization": self.token,
            "Content-Type": "application/json",
            "User-Agent": (
                "Mozilla/5.0 (Linux; Android 13; Mobile) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Mobile Safari/537.36"
            ),
            "X-Debug-Options": "bugReporterEnabled",
        }

    async def baglan(self):
        if not self.token:
            print("Hata: Once token girmelisin.")
            return
        if self.client:
            try:
                await self.client.close()
            except Exception:
                pass

        intents = discord.Intents.default()
        self.client = discord.Client(intents=intents)

        @self.client.event
        async def on_ready():
            print(f"Giris basarili: {self.client.user} (ID: {self.client.user.id})")

        asyncio.create_task(self.client.start(self.token))
        for _ in range(10):
            if self.client.is_ready():
                return
            await asyncio.sleep(0.5)
        print("Baglanti denemesi baslatildi; hazir durumu bekleniyor.")

    async def orbs_katil(self, gorev_id: str, konum: str = "quest_home_desktop"):
        if not self.token:
            print("Hata: Once [1] ile token gir.")
            return
        url = f"{self.api_base}/quests/{gorev_id}/enroll"
        govde = {"location": konum}
        async with aiohttp.ClientSession() as oturum:
            async with oturum.post(url, headers=self.basliklar(), json=govde) as yanit:
                metin = await yanit.text()
                print(f"HTTP Durum Kodu : {yanit.status}")
                print(f"Kullanilan Konum : {konum}")
                print(f"Sunucu Yaniti    : {metin}")

    async def gorevleri_listele(self):
        if not self.token:
            print("Hata: Once [1] ile token gir.")
            return
        url = f"{self.api_base}/quests/@me"
        async with aiohttp.ClientSession() as oturum:
            async with oturum.get(url, headers=self.basliklar()) as yanit:
                metin = await yanit.text()
                print(f"HTTP Durum Kodu : {yanit.status}")
                if yanit.status != 200:
                    print(f"Yanit : {metin}")
                    return
                try:
                    veri = json.loads(metin)
                    gorevler = veri.get("quests", [])
                    if not gorevler:
                        print("Aktif gorev bulunamadi.")
                        return
                    for g in gorevler:
                        gid = g.get("id")
                        cfg = g.get("config", {})
                        ad = cfg.get("messages", {}).get("quest_name", "Isimsiz Gorev")
                        print(f"- ID: {gid} | Ad: {ad}")
                except Exception as exc:
                    print(f"Veri ayristirma hatasi: {exc}")
                    print(metin)

    async def ilerleme_gonder(self, gorev_id: str, saniye: float):
        if not self.token:
            print("Hata: Once [1] ile token gir.")
            return
        url = f"{self.api_base}/quests/{gorev_id}/video-progress"
        govde = {"timestamp": saniye}
        async with aiohttp.ClientSession() as oturum:
            async with oturum.post(url, headers=self.basliklar(), json=govde) as yanit:
                metin = await yanit.text()
                print(f"HTTP Durum Kodu : {yanit.status}")
                print(f"Gonderilen Zaman: {saniye}")
                print(f"Sunucu Yaniti    : {metin}")

    async def kanal_klonla(self, kaynak_id: int, hedef_id: int):
        if not self.client or not self.client.is_ready():
            print("Hata: Once [1] ile hesaba baglan.")
            return
        kaynak = self.client.get_guild(kaynak_id)
        hedef = self.client.get_guild(hedef_id)
        if not kaynak or not hedef:
            print("Hata: Kaynak veya hedef sunucu bulunamadi.")
            return
        for kanal in kaynak.text_channels:
            try:
                await hedef.create_text_channel(name=kanal.name)
                print(f"Olusturuldu: #{kanal.name}")
            except Exception as exc:
                print(f"Hata (#{kanal.name}): {exc}")

    async def calistir(self):
        while True:
            self.menu_yazdir()
            secim = input("Seciminiz: ").strip()

            if secim == "1":
                self.token = input("Discord Token: ").strip()
                await self.baglan()
                input("\nDevam etmek icin Enter'a basin...")

            elif secim == "2":
                gid = input("Gorev (Quest) ID: ").strip()
                konum = (
                    input("Konum [quest_home_desktop]: ").strip()
                    or "quest_home_desktop"
                )
                if gid:
                    await self.orbs_katil(gid, konum)
                else:
                    print("Gorev ID bos birakilamaz.")
                input("\nDevam etmek icin Enter'a basin...")

            elif secim == "3":
                await self.gorevleri_listele()
                input("\nDevam etmek icin Enter'a basin...")

            elif secim == "4":
                gid = input("Gorev (Quest) ID: ").strip()
                zaman_str = input("Zaman Damgasi (saniye, ornek 15.5): ").strip()
                if gid and zaman_str:
                    try:
                        await self.ilerleme_gonder(gid, float(zaman_str))
                    except ValueError:
                        print("Gecerli bir sayi gir.")
                else:
                    print("Eksik bilgi girdin.")
                input("\nDevam etmek icin Enter'a basin...")

            elif secim == "5":
                try:
                    k_id = int(input("Kaynak Sunucu ID: ").strip())
                    h_id = int(input("Hedef Sunucu ID: ").strip())
                    await self.kanal_klonla(k_id, h_id)
                except ValueError:
                    print("Sunucu ID'leri sayisal olmalidir.")
                input("\nDevam etmek icin Enter'a basin...")

            elif secim == "0":
                if self.client:
                    try:
                        await self.client.close()
                    except Exception:
                        pass
                print("Cikis yapiliyor...")
                sys.exit(0)


if __name__ == "__main__":
    try:
        asyncio.run(CheatBloxPanel().calistir())
    except KeyboardInterrupt:
        print("\nIslem durduruldu.")
        sys.exit(0)
