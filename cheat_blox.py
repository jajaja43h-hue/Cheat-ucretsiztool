import asyncio
import json
import os
import random
import sys
import time
import aiohttp
import discord

TOKENS_FILE = "tokens.json"
DISCORD_API = "https://discord.com/api/v9"


def clear_screen():
    os.system("clear")


def intro_animation():
    clear_screen()
    print("\033[1;36m>>> CHEAT BLOX FREE TOOLS <<<\033[0m")
    print("\033[0;37m----------------------------------------\033[0m")

    width = 24
    stages = [
        "cekirdek yukleniyor",
        "hesap kasasi okunuyor",
        "arayuz aciliyor",
    ]

    for label in stages:
        for pos in range(width + 1):
            filled = "=" * pos
            pointer = ">" if pos < width else ""
            empty = " " * (width - pos - (1 if pointer else 0))
            pct = int((pos / width) * 100)
            sys.stdout.write(f"\r\033[1;33m[{filled}{pointer}{empty}]\033[0m {pct:3d}% | {label}")
            sys.stdout.flush()
            time.sleep(0.015)
        sys.stdout.write(f"\r\033[1;32m[{'=' * width}]\033[0m 100% | {label} [OK]\n")
        sys.stdout.flush()

    print("\033[0;37m----------------------------------------\033[0m\n")
    time.sleep(0.2)


def load_tokens() -> list[dict]:
    if not os.path.exists(TOKENS_FILE):
        return []
    try:
        with open(TOKENS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except Exception:
        return []


def save_tokens(tokens: list[dict]):
    with open(TOKENS_FILE, "w", encoding="utf-8") as f:
        json.dump(tokens, f, ensure_ascii=False, indent=2)


async def human_delay(min_s: float = 0.45, max_s: float = 1.05):
    await asyncio.sleep(random.uniform(min_s, max_s))


def has_manage_permissions(member: discord.Member) -> bool:
    perms = member.guild_permissions
    return bool(perms.administrator or perms.manage_channels or perms.manage_guild)


def clean_name(raw_name, fallback: str, max_len: int = 100) -> str:
    if isinstance(raw_name, str):
        cleaned = raw_name.strip()
        if cleaned:
            return cleaned[:max_len]
    return fallback


async def validate_token(token: str):
    if not token or len(token) < 20:
        return False, None, "Token bos veya gecersiz formatta."

    client = discord.Client()
    result = {"ok": False, "user": None, "user_id": None, "error": None}

    @client.event
    async def on_ready():
        result["ok"] = True
        result["user"] = str(client.user)
        result["user_id"] = str(client.user.id)
        await client.close()

    try:
        await asyncio.wait_for(client.start(token), timeout=20)
    except discord.LoginFailure:
        result["error"] = "Token gecersiz."
    except asyncio.TimeoutError:
        result["error"] = "Baglanti zaman asimina ugradi."
    except Exception as exc:
        result["error"] = f"Dogrulama hatasi: {exc}"
    finally:
        if not client.is_closed():
            await client.close()

    return result["ok"], result["user"], result["user_id"], result["error"]


def add_token_flow():
    while True:
        token = input("\nEklenecek Hesap Tokeni: ").strip()
        print("Token kontrol ediliyor...")
        ok, user_str, user_id, err = asyncio.run(validate_token(token))
        if not ok:
            print(f"\033[1;31m{err} Tekrar deneyin.\033[0m")
            continue

        tokens = load_tokens()
        for item in tokens:
            if item.get("token") == token or item.get("user_id") == user_id:
                item["token"] = token
                item["label"] = user_str
                save_tokens(tokens)
                print(f"\033[1;32mHesap guncellendi: {user_str}\033[0m")
                return

        tokens.append({"label": user_str, "user_id": user_id, "token": token})
        save_tokens(tokens)
        print(f"\033[1;32mToken kaydedildi: {user_str}\033[0m")
        return


def remove_token_flow():
    tokens = load_tokens()
    if not tokens:
        print("\033[1;33mKayitli token bulunamadi.\033[0m")
        return

    print("\n\033[1;35m--- KAYITLI HESAPLAR ---\033[0m")
    for idx, item in enumerate(tokens, start=1):
        print(f"  {idx}) {item.get('label', 'Bilinmeyen Hesap')}")
    print("  0) Vazgec")

    sec = input("\nKaldirilacak hesap no: ").strip()
    if sec == "0":
        return

    if not sec.isdigit() or not (1 <= int(sec) <= len(tokens)):
        print("\033[1;31mGecersiz numara.\033[0m")
        return

    removed = tokens.pop(int(sec) - 1)
    save_tokens(tokens)
    print(f"\033[1;32mKaldirildi: {removed.get('label', 'Hesap')}\033[0m")


def choose_saved_account() -> str | None:
    tokens = load_tokens()
    if not tokens:
        print("\033[1;31mKayitli token yok. Once 'Token Ekle' secenegini kullanin.\033[0m")
        return None

    if len(tokens) == 1:
        print(f"\033[1;32mSecili hesap: {tokens[0].get('label')}\033[0m")
        return tokens[0]["token"]

    print("\n\033[1;35m--- HESAP SEC ---\033[0m")
    for idx, item in enumerate(tokens, start=1):
        print(f"  {idx}) {item.get('label', 'Bilinmeyen Hesap')}")

    while True:
        sec = input("\nHesap numarasi: ").strip()
        if sec.isdigit() and 1 <= int(sec) <= len(tokens):
            return tokens[int(sec) - 1]["token"]
        print("\033[1;31mGecersiz secim, tekrar girin.\033[0m")


async def fetch_guild_safe(client: discord.Client, guild_id: int):
    guild = client.get_guild(guild_id)
    if guild is None:
        try:
            guild = await client.fetch_guild(guild_id)
        except Exception:
            return None
    return guild


async def fetch_channels_safe(guild: discord.Guild):
    try:
        channels = await guild.fetch_channels()
        if channels:
            return list(channels)
    except Exception:
        pass
    return list(guild.channels)


async def fetch_emojis_safe(guild: discord.Guild):
    try:
        emojis = await guild.fetch_emojis()
        if emojis is not None:
            return list(emojis)
    except Exception:
        pass
    return list(getattr(guild, "emojis", []))


async def clear_target_guild(target_guild: discord.Guild):
    print(f"\n\033[1;33m'{target_guild.name}' sunucusundaki mevcut kanallar ve emojiler temizleniyor...\033[0m")
    existing_channels = await fetch_channels_safe(target_guild)

    non_categories = [ch for ch in existing_channels if not isinstance(ch, discord.CategoryChannel)]
    categories = [ch for ch in existing_channels if isinstance(ch, discord.CategoryChannel)]

    for ch in non_categories:
        ch_label = clean_name(getattr(ch, "name", None), f"kanal-{ch.id}")
        try:
            await ch.delete(reason="Cheat Blox Free Tools - Temizleme")
            print(f"  [-] Silindi: {ch_label}")
        except Exception as exc:
            print(f"  [!] '{ch_label}' silinemedi ({exc})")
        await human_delay(0.35, 0.8)

    for cat in categories:
        cat_label = clean_name(getattr(cat, "name", None), f"kategori-{cat.id}")
        try:
            await cat.delete(reason="Cheat Blox Free Tools - Kategori Temizleme")
            print(f"  [-] Kategori silindi: {cat_label}")
        except Exception as exc:
            print(f"  [!] '{cat_label}' silinemedi ({exc})")
        await human_delay(0.35, 0.8)

    existing_emojis = await fetch_emojis_safe(target_guild)
    for em in existing_emojis:
        try:
            await em.delete(reason="Cheat Blox Free Tools - Emoji Temizleme")
            print(f"  [-] Eski emoji silindi: :{em.name}:")
        except Exception as exc:
            print(f"  [!] ':{getattr(em, 'name', em.id)}:' silinemedi ({exc})")
        await human_delay(0.35, 0.75)


async def copy_emojis(source_guild: discord.Guild, target_guild: discord.Guild):
    emojis = await fetch_emojis_safe(source_guild)
    if not emojis:
        print("\n[i] 1. sunucuda kopyalanacak ozel emoji bulunamadi.")
        return

    print(f"\n\033[1;33m{len(emojis)} adet emoji aktariliyor...\033[0m")
    for idx, em in enumerate(emojis, start=1):
        em_name = clean_name(getattr(em, "name", None), f"emoji_{idx}", max_len=32)
        try:
            img_bytes = await em.read()
            await target_guild.create_custom_emoji(
                name=em_name,
                image=img_bytes,
                reason="Cheat Blox Free Tools - Emoji Kopyalama",
            )
            print(f"  [:)] Emoji aktarildi: :{em_name}:")
        except Exception as exc:
            print(f"  [!] ':{em_name}:' aktarilamadi ({exc})")
        await human_delay(0.55, 1.15)


async def copy_guild_structure(client: discord.Client, source_id: int, target_id: int):
    source_guild = await fetch_guild_safe(client, source_id)
    target_guild = await fetch_guild_safe(client, target_id)

    if source_guild is None:
        print(f"\033[1;31mHata: 1. sunucu (ID: {source_id}) bulunamadi veya erisim yok.\033[0m")
        return

    if target_guild is None:
        print(f"\033[1;31mHata: 2. sunucu (ID: {target_id}) bulunamadi veya erisim yok.\033[0m")
        return

    target_member = target_guild.me
    if target_member is None:
        try:
            target_member = await target_guild.fetch_member(client.user.id)
        except Exception:
            target_member = None

    if target_member is None or not has_manage_permissions(target_member):
        print(f"\033[1;31mYetki Hatasi: '{target_guild.name}' sunucusunda yeterli yetkiniz yok.\033[0m")
        return

    source_channels = await fetch_channels_safe(source_guild)
    if not source_channels:
        print("\033[1;31mHata: 1. sunucudan kanal listesi alinamadi.\033[0m")
        return

    await clear_target_guild(target_guild)

    print(f"\n\033[1;32m'{source_guild.name}' -> '{target_guild.name}' aktarimi basliyor...\033[0m")

    categories = [ch for ch in source_channels if isinstance(ch, discord.CategoryChannel)]
    categories.sort(key=lambda c: getattr(c, "position", 0))

    category_map = {}
    for idx, cat in enumerate(categories, start=1):
        cat_name = clean_name(getattr(cat, "name", None), f"kategori-{idx}")
        try:
            new_cat = await target_guild.create_category(
                name=cat_name,
                position=getattr(cat, "position", idx - 1),
                reason="Cheat Blox Free Tools - Sunucu Kopyalama",
            )
            category_map[cat.id] = new_cat
            print(f"[+] Kategori: {cat_name}")
        except Exception as exc:
            print(f"[!] Kategori olusturulamadi '{cat_name}' ({exc})")
        await human_delay(0.45, 1.0)

    other_channels = [ch for ch in source_channels if not isinstance(ch, discord.CategoryChannel)]
    other_channels.sort(key=lambda ch: getattr(ch, "position", 0))

    for idx, ch in enumerate(other_channels, start=1):
        ch_name = clean_name(getattr(ch, "name", None), f"kanal-{idx}")
        parent_cat = category_map.get(getattr(ch, "category_id", None))

        try:
            if isinstance(ch, discord.TextChannel):
                await target_guild.create_text_channel(
                    name=ch_name,
                    category=parent_cat,
                    position=getattr(ch, "position", idx - 1),
                    topic=getattr(ch, "topic", None),
                    slowmode_delay=getattr(ch, "slowmode_delay", 0) or 0,
                    nsfw=bool(getattr(ch, "nsfw", False)),
                    reason="Cheat Blox Free Tools - Sunucu Kopyalama",
                )
                print(f"  [#] Metin: {ch_name}")
            elif isinstance(ch, discord.VoiceChannel):
                raw_bitrate = getattr(ch, "bitrate", 64000) or 64000
                safe_bitrate = min(raw_bitrate, target_guild.bitrate_limit)
                await target_guild.create_voice_channel(
                    name=ch_name,
                    category=parent_cat,
                    position=getattr(ch, "position", idx - 1),
                    bitrate=safe_bitrate,
                    user_limit=getattr(ch, "user_limit", 0) or 0,
                    reason="Cheat Blox Free Tools - Sunucu Kopyalama",
                )
                print(f"  [S] Ses: {ch_name}")
            elif isinstance(ch, discord.ForumChannel) and hasattr(target_guild, "create_forum"):
                await target_guild.create_forum(
                    name=ch_name,
                    category=parent_cat,
                    position=getattr(ch, "position", idx - 1),
                    topic=getattr(ch, "topic", None),
                    nsfw=bool(getattr(ch, "nsfw", False)),
                    slowmode_delay=getattr(ch, "slowmode_delay", 0) or 0,
                    reason="Cheat Blox Free Tools - Sunucu Kopyalama",
                )
                print(f"  [F] Forum: {ch_name}")
            elif isinstance(ch, discord.StageChannel) and hasattr(target_guild, "create_stage_channel"):
                await target_guild.create_stage_channel(
                    name=ch_name,
                    category=parent_cat,
                    position=getattr(ch, "position", idx - 1),
                    topic=getattr(ch, "topic", None),
                    reason="Cheat Blox Free Tools - Sunucu Kopyalama",
                )
                print(f"  [Y] Sahne: {ch_name}")
            else:
                await target_guild.create_text_channel(
                    name=ch_name,
                    category=parent_cat,
                    position=getattr(ch, "position", idx - 1),
                    reason="Cheat Blox Free Tools - Sunucu Kopyalama",
                )
                print(f"  [?] Varsayilan Metin olarak aktarildi: {ch_name}")
        except Exception as exc:
            print(f"  [!] '{ch_name}' atlandi ({exc})")

        await human_delay(0.45, 1.0)

    await copy_emojis(source_guild, target_guild)
    print(f"\n\033[1;32mTamamlandi: '{source_guild.name}' -> '{target_guild.name}'\033[0m")


async def run_clone_flow(token: str, source_id: int, target_id: int):
    client = discord.Client()

    @client.event
    async def on_ready():
        print(f"\nOturum acildi: {client.user}")
        try:
            await copy_guild_structure(client, source_id, target_id)
        finally:
            await client.close()

    await client.start(token)


async def orbs_quest_worker(token: str):
    """Aktif Discord gorevlerini listeler, kabul eder ve desteklenen video gorevlerinde ilerleme dener."""
    headers = {
        "Authorization": token,
        "Content-Type": "application/json",
    }

    async with aiohttp.ClientSession(headers=headers) as session:
        async with session.get(f"{DISCORD_API}/quests/@me") as resp:
            if resp.status != 200:
                print(f"\033[1;31mGorev listesi alinamadi (HTTP {resp.status}).\033[0m")
                return
            data = await resp.json()

        quests = data.get("quests") if isinstance(data, dict) else data
        if not isinstance(quests, list) or not quests:
            print("\033[1;33mSu an aktif gorev bulunamadi.\033[0m")
            return

        print(f"\n\033[1;36m{len(quests)} adet gorev bulundu:\033[0m")
        for q in quests:
            q_id = q.get("id")
            cfg = q.get("config", {})
            title = cfg.get("messages", {}).get("quest_name") or cfg.get("application", {}).get("name") or q_id
            user_status = q.get("user_status") or {}
            enrolled_at = user_status.get("enrolled_at")
            completed_at = user_status.get("completed_at")

            print(f"\n- Gorev: {title} (ID: {q_id})")
            if completed_at:
                print("  Durum: Zaten tamamlanmis.")
                continue

            if not enrolled_at:
                async with session.post(f"{DISCORD_API}/quests/{q_id}/enroll", json={}) as enroll_resp:
                    if enroll_resp.status in (200, 201, 204):
                        print("  [+] Gorev kabul edildi.")
                    else:
                        print(f"  [!] Gorev kabul edilemedi (HTTP {enroll_resp.status}).")
                        continue
                await human_delay(0.8, 1.5)

            tasks = cfg.get("task_config", {}).get("tasks", {})
            if "WATCH_VIDEO" in tasks or "WATCH_VIDEO_ON_MOBILE" in tasks:
                task_key = "WATCH_VIDEO" if "WATCH_VIDEO" in tasks else "WATCH_VIDEO_ON_MOBILE"
                target_sec = tasks[task_key].get("target", 60)
                current_sec = (
                    user_status.get("progress", {})
                    .get(task_key, {})
                    .get("value", 0)
                )
                print(f"  [>] Video ilerlemesi: {current_sec}/{target_sec} sn")
                while current_sec < target_sec:
                    current_sec = min(target_sec, current_sec + random.randint(8, 15))
                    payload = {"timestamp": current_sec}
                    async with session.post(f"{DISCORD_API}/quests/{q_id}/video-progress", json=payload) as p_resp:
                        if p_resp.status not in (200, 204):
                            print(f"  [!] Video ilerleme yaniti: HTTP {p_resp.status}")
                            break
                    print(f"      Ilerleme gonderildi: {current_sec}/{target_sec} sn")
                    await human_delay(3.0, 5.0)
            else:
                print("  [i] Bu gorev masaustu/cihaz aktivitesi gerektirebilir; Termux ortaminda tam emulasyon yapilmaz.")


async def keep_account_online(token: str, status_choice: str):
    status_map = {
        "1": discord.Status.online,
        "2": discord.Status.idle,
        "3": discord.Status.dnd,
    }
    target_status = status_map.get(status_choice, discord.Status.online)
    client = discord.Client(status=target_status)

    @client.event
    async def on_ready():
        clear_screen()
        print(f"\033[1;32mHESAP AKTIF TUTULUYOR: {client.user}\033[0m")
        print(f"Durum: {target_status.name.upper()}")
        print("Kapatmak icin CTRL+C tuslarina basin...\n")

    try:
        await client.start(token)
    except asyncio.CancelledError:
        pass
    finally:
        if not client.is_closed():
            await client.close()


def show_menu():
    print("\033[1;35m[ CHEAT BLOX FREE TOOLS ]\033[0m")
    print("  1) Self - Bot (Sunucu Kopyalama + Emoji)")
    print("  2) Orbs Kasma")
    print("  3) Hesap Aktif Gosterme")
    print("  4) Token Ekle")
    print("  5) Token Kaldir")
    print("  0) Cikis")
    return input("\nSecim: ").strip()


def main():
    intro_animation()

    while True:
        choice = show_menu()

        if choice == "0":
            print("Cikis yapildi.")
            break

        if choice == "4":
            add_token_flow()
            input("\nMenuye donmek icin Enter'a basin...")
            print()
            continue

        if choice == "5":
            remove_token_flow()
            input("\nMenuye donmek icin Enter'a basin...")
            print()
            continue

        if choice == "1":
            token = choose_saved_account()
            if not token:
                input("\nMenuye donmek icin Enter'a basin...")
                print()
                continue
            try:
                source_id = int(input("1. Sunucu ID (Kopyalanacak): ").strip())
                target_id = int(input("2. Sunucu ID (Hedef - Yetkili oldugunuz): ").strip())
            except ValueError:
                print("\033[1;31mHata: Sunucu ID sadece rakam olmalidir.\033[0m\n")
                time.sleep(0.7)
                continue

            try:
                asyncio.run(run_clone_flow(token, source_id, target_id))
            except Exception as exc:
                print(f"\033[1;31mKopyalama hatasi: {exc}\033[0m")

            input("\nMenuye donmek icin Enter'a basin...")
            print()
            continue

        if choice == "2":
            token = choose_saved_account()
            if not token:
                input("\nMenuye donmek icin Enter'a basin...")
                print()
                continue
            try:
                asyncio.run(orbs_quest_worker(token))
            except Exception as exc:
                print(f"\033[1;31mOrbs islem hatasi: {exc}\033[0m")

            input("\nMenuye donmek icin Enter'a basin...")
            print()
            continue

        if choice == "3":
            token = choose_saved_account()
            if not token:
                input("\nMenuye donmek icin Enter'a basin...")
                print()
                continue
            print("\nDurum secin: 1) Cevrimici (Online)  2) Bosta (Idle)  3) Rahatsiz Etmeyin (DND)")
            st = input("Secim (1-3): ").strip()
            try:
                asyncio.run(keep_account_online(token, st))
            except KeyboardInterrupt:
                print("\n\033[1;33mAktif gosterme durduruldu, menuye donuluyor...\033[0m")
            except Exception as exc:
                print(f"\033[1;31mBaglanti hatasi: {exc}\033[0m")

            time.sleep(0.6)
            continue

        print("\033[1;31mGecersiz secim.\033[0m\n")
        time.sleep(0.5)


if __name__ == "__main__":
    main()
