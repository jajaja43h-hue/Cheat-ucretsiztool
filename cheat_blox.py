import asyncio
import base64
import json
import os
import random
import sys
import time
import aiohttp
import discord

TOKENS_FILE = "tokens.json"
DISCORD_API = "https://discord.com/api/v9"

SUPER_PROPERTIES_RAW = {
    "os": "Android",
    "browser": "Discord Android",
    "device": "SM-G998B",
    "system_locale": "tr-TR",
    "client_version": "256.0 - Stable",
    "release_channel": "stable",
}
SUPER_PROPERTIES_B64 = base64.b64encode(
    json.dumps(SUPER_PROPERTIES_RAW, separators=(",", ":")).encode("utf-8")
).decode("ascii")


def clear():
    os.system("clear")


def splash():
    clear()
    print("FREE TOOLS")
    print("----------")
    for label in ("moduller", "ag", "hazir"):
        sys.stdout.write(f"\r[{label:<8}] yukleniyor...")
        sys.stdout.flush()
        time.sleep(0.15)
    print("\r[hazir   ] tamam.       \n")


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


async def delay(a: float = 0.45, b: float = 1.0):
    await asyncio.sleep(random.uniform(a, b))


def can_manage_guild(member: discord.Member) -> bool:
    p = member.guild_permissions
    return bool(p.administrator or p.manage_channels or p.manage_guild)


def clean_str(val, fallback: str, limit: int = 100) -> str:
    if isinstance(val, str):
        s = val.strip()
        if s:
            return s[:limit]
    return fallback


def discord_headers(token: str) -> dict:
    return {
        "Authorization": token,
        "Content-Type": "application/json",
        "Accept": "*/*",
        "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8",
        "X-Super-Properties": SUPER_PROPERTIES_B64,
        "X-Discord-Locale": "tr",
        "User-Agent": (
            "Mozilla/5.0 (Linux; Android 14; SM-G998B) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/128.0.0.0 Mobile Safari/537.36"
        ),
        "Origin": "https://discord.com",
        "Referer": "https://discord.com/quests",
    }


async def check_token(token: str):
    if not token or len(token) < 20:
        return False, None, None, "Gecersiz token formati."

    client = discord.Client()
    state = {"ok": False, "tag": None, "uid": None, "err": None}

    @client.event
    async def on_ready():
        state["ok"] = True
        state["tag"] = str(client.user)
        state["uid"] = str(client.user.id)
        await client.close()

    try:
        await asyncio.wait_for(client.start(token), timeout=20)
    except discord.LoginFailure:
        state["err"] = "Token hatali."
    except asyncio.TimeoutError:
        state["err"] = "Zaman asimi."
    except Exception as exc:
        state["err"] = str(exc)
    finally:
        if not client.is_closed():
            await client.close()

    return state["ok"], state["tag"], state["uid"], state["err"]


def add_token():
    while True:
        tok = input("\nToken: ").strip()
        print("Kontrol ediliyor...")
        ok, tag, uid, err = asyncio.run(check_token(tok))
        if not ok:
            print(f"Hata: {err}")
            continue

        tokens = load_tokens()
        for item in tokens:
            if item.get("token") == tok or item.get("user_id") == uid:
                item["token"] = tok
                item["label"] = tag
                save_tokens(tokens)
                print(f"Guncellendi: {tag}")
                return

        tokens.append({"label": tag, "user_id": uid, "token": tok})
        save_tokens(tokens)
        print(f"Kaydedildi: {tag}")
        return


def remove_token():
    tokens = load_tokens()
    if not tokens:
        print("\nKayitli token yok.")
        return

    print("\nHesaplar:")
    for i, item in enumerate(tokens, 1):
        print(f"  {i}) {item.get('label', 'Hesap')}")
    print("  0) Iptal")

    sel = input("Silinecek no: ").strip()
    if sel == "0":
        return
    if not sel.isdigit() or not (1 <= int(sel) <= len(tokens)):
        print("Gecersiz secim.")
        return

    removed = tokens.pop(int(sel) - 1)
    save_tokens(tokens)
    print(f"Silindi: {removed.get('label', 'Hesap')}")


def pick_token() -> str | None:
    tokens = load_tokens()
    if not tokens:
        print("\nKayitli token yok. Once 4 ile token ekleyin.")
        return None
    if len(tokens) == 1:
        print(f"\nHesap: {tokens[0].get('label')}")
        return tokens[0]["token"]

    print("\nHesap sec:")
    for i, item in enumerate(tokens, 1):
        print(f"  {i}) {item.get('label', 'Hesap')}")

    while True:
        sel = input("No: ").strip()
        if sel.isdigit() and 1 <= int(sel) <= len(tokens):
            return tokens[int(sel) - 1]["token"]
        print("Gecersiz secim.")


async def get_guild(client: discord.Client, gid: int):
    g = client.get_guild(gid)
    if g is None:
        try:
            g = await client.fetch_guild(gid)
        except Exception:
            return None
    return g


async def get_channels(guild: discord.Guild):
    try:
        ch_list = await guild.fetch_channels()
        if ch_list:
            return list(ch_list)
    except Exception:
        pass
    return list(guild.channels)


async def get_emojis(guild: discord.Guild):
    try:
        em_list = await guild.fetch_emojis()
        if em_list is not None:
            return list(em_list)
    except Exception:
        pass
    return list(getattr(guild, "emojis", []))


async def wipe_target(target: discord.Guild):
    print("\nHedef sunucu temizleniyor...")
    channels = await get_channels(target)
    non_cats = [c for c in channels if not isinstance(c, discord.CategoryChannel)]
    cats = [c for c in channels if isinstance(c, discord.CategoryChannel)]

    for c in non_cats:
        name = clean_str(getattr(c, "name", None), f"ch-{c.id}")
        try:
            await c.delete(reason="Sunucu kopyalama temizlik")
            print(f"  - silindi: {name}")
        except Exception as exc:
            print(f"  ! atlandi ({name}): {exc}")
        await delay(0.35, 0.75)

    for c in cats:
        name = clean_str(getattr(c, "name", None), f"cat-{c.id}")
        try:
            await c.delete(reason="Sunucu kopyalama kategori temizlik")
            print(f"  - kategori silindi: {name}")
        except Exception as exc:
            print(f"  ! atlandi ({name}): {exc}")
        await delay(0.35, 0.75)

    emojis = await get_emojis(target)
    for em in emojis:
        try:
            await em.delete(reason="Sunucu kopyalama emoji temizlik")
            print(f"  - emoji silindi: :{em.name}:")
        except Exception as exc:
            print(f"  ! emoji atlandi: {exc}")
        await delay(0.35, 0.7)


async def copy_guild(client: discord.Client, src_id: int, dst_id: int):
    src = await get_guild(client, src_id)
    dst = await get_guild(client, dst_id)

    if src is None or dst is None:
        print("Hata: Sunucu bulunamadi veya erisim yok.")
        return

    me = dst.me
    if me is None:
        try:
            me = await dst.fetch_member(client.user.id)
        except Exception:
            me = None

    if me is None or not can_manage_guild(me):
        print("Hata: Hedef sunucuda gerekli yetki yok.")
        return

    src_channels = await get_channels(src)
    if not src_channels:
        print("Hata: Kaynak sunucuda kanal okunamadi.")
        return

    await wipe_target(dst)
    print(f"\nAktarim: {src.name} -> {dst.name}")

    cats = sorted(
        [c for c in src_channels if isinstance(c, discord.CategoryChannel)],
        key=lambda c: getattr(c, "position", 0),
    )
    cat_map = {}

    for idx, cat in enumerate(cats, 1):
        cname = clean_str(getattr(cat, "name", None), f"kategori-{idx}")
        try:
            created = await dst.create_category(
                name=cname,
                position=getattr(cat, "position", idx - 1),
                reason="Sunucu kopyalama",
            )
            cat_map[cat.id] = created
            print(f"  + kategori: {cname}")
        except Exception as exc:
            print(f"  ! kategori hatasi ({cname}): {exc}")
        await delay(0.45, 0.95)

    others = sorted(
        [c for c in src_channels if not isinstance(c, discord.CategoryChannel)],
        key=lambda c: getattr(c, "position", 0),
    )

    for idx, ch in enumerate(others, 1):
        ch_name = clean_str(getattr(ch, "name", None), f"kanal-{idx}")
        parent = cat_map.get(getattr(ch, "category_id", None))
        pos = getattr(ch, "position", idx - 1)

        try:
            if isinstance(ch, discord.TextChannel):
                await dst.create_text_channel(
                    name=ch_name,
                    category=parent,
                    position=pos,
                    topic=getattr(ch, "topic", None),
                    slowmode_delay=getattr(ch, "slowmode_delay", 0) or 0,
                    nsfw=bool(getattr(ch, "nsfw", False)),
                    reason="Sunucu kopyalama",
                )
                print(f"  # {ch_name}")
            elif isinstance(ch, discord.VoiceChannel):
                br = min(getattr(ch, "bitrate", 64000) or 64000, dst.bitrate_limit)
                await dst.create_voice_channel(
                    name=ch_name,
                    category=parent,
                    position=pos,
                    bitrate=br,
                    user_limit=getattr(ch, "user_limit", 0) or 0,
                    reason="Sunucu kopyalama",
                )
                print(f"  s {ch_name}")
            elif isinstance(ch, discord.ForumChannel) and hasattr(dst, "create_forum"):
                await dst.create_forum(
                    name=ch_name,
                    category=parent,
                    position=pos,
                    topic=getattr(ch, "topic", None),
                    nsfw=bool(getattr(ch, "nsfw", False)),
                    slowmode_delay=getattr(ch, "slowmode_delay", 0) or 0,
                    reason="Sunucu kopyalama",
                )
                print(f"  f {ch_name}")
            elif isinstance(ch, discord.StageChannel) and hasattr(dst, "create_stage_channel"):
                await dst.create_stage_channel(
                    name=ch_name,
                    category=parent,
                    position=pos,
                    topic=getattr(ch, "topic", None),
                    reason="Sunucu kopyalama",
                )
                print(f"  y {ch_name}")
            else:
                await dst.create_text_channel(
                    name=ch_name,
                    category=parent,
                    position=pos,
                    reason="Sunucu kopyalama",
                )
                print(f"  # {ch_name}")
        except Exception as exc:
            print(f"  ! atlandi ({ch_name}): {exc}")

        await delay(0.45, 0.95)

    emojis = await get_emojis(src)
    print(f"\nEmojiler ({len(emojis)}):")
    for idx, em in enumerate(emojis, 1):
        ename = clean_str(getattr(em, "name", None), f"emoji_{idx}", 32)
        try:
            raw_img = await em.read()
            await dst.create_custom_emoji(
                name=ename,
                image=raw_img,
                reason="Emoji kopyalama",
            )
            print(f"  + :{ename}:")
        except Exception as exc:
            print(f"  ! :{ename}: ({exc})")
        await delay(0.55, 1.1)

    print("\nTamamlandi.")


async def run_copy(token: str, src_id: int, dst_id: int):
    client = discord.Client()

    @client.event
    async def on_ready():
        try:
            await copy_guild(client, src_id, dst_id)
        finally:
            await client.close()

    await client.start(token)


async def run_orbs(token: str):
    headers = discord_headers(token)
    async with aiohttp.ClientSession(headers=headers) as session:
        async with session.get(f"{DISCORD_API}/quests/@me") as r:
            if r.status != 200:
                body = await r.text()
                print(f"Gorev listesi alinamadi (HTTP {r.status}): {body[:160]}")
                return
            data = await r.json()

        quests = data.get("quests") if isinstance(data, dict) else data
        if not isinstance(quests, list) or not quests:
            print("Aktif gorev bulunamadi.")
            return

        for q in quests:
            qid = q.get("id")
            cfg = q.get("config") or {}
            title = (
                (cfg.get("messages") or {}).get("quest_name")
                or (cfg.get("application") or {}).get("name")
                or str(qid)
            )
            status = q.get("user_status") or {}
            if status.get("completed_at"):
                print(f"[tamam] {title}")
                continue

            print(f"\n[gorev] {title} ({qid})")
            if not status.get("enrolled_at"):
                async with session.post(f"{DISCORD_API}/quests/{qid}/enroll", json={}) as er:
                    if er.status in (200, 201, 204):
                        print("  kabul edildi")
                    else:
                        err_txt = await er.text()
                        print(f"  kabul hatasi ({er.status}): {err_txt[:120]}")
                        continue
                await delay(0.9, 1.6)

            tasks = ((cfg.get("task_config") or {}).get("tasks")) or {}
            vid_task = None
            for k in ("WATCH_VIDEO", "WATCH_VIDEO_ON_MOBILE"):
                if k in tasks:
                    vid_task = (k, tasks[k])
                    break

            if vid_task:
                tkey, tcfg = vid_task
                target_sec = int(tcfg.get("target", 60))
                prog_map = status.get("progress") or {}
                cur_sec = float(((prog_map.get(tkey) or {}).get("value")) or 0)
                print(f"  video ilerleme: {int(cur_sec)}/{target_sec}s")
                while cur_sec < target_sec:
                    cur_sec = min(float(target_sec), cur_sec + random.uniform(7.0, 13.0))
                    async with session.post(
                        f"{DISCORD_API}/quests/{qid}/video-progress",
                        json={"timestamp": round(cur_sec, 2)},
                    ) as pr:
                        if pr.status not in (200, 204):
                            ptxt = await pr.text()
                            print(f"  ilerleme yaniti ({pr.status}): {ptxt[:120]}")
                            break
                    print(f"  -> {int(cur_sec)}/{target_sec}s")
                    await delay(3.2, 5.5)
            else:
                task_names = ", ".join(tasks.keys()) if tasks else "bilinmiyor"
                print(f"  atlandi: gorev tipi ({task_names}) Termux uzerinden tamamlanamiyor.")


async def keep_online(token: str, mode: str):
    st_map = {"1": discord.Status.online, "2": discord.Status.idle, "3": discord.Status.dnd}
    st = st_map.get(mode, discord.Status.online)
    client = discord.Client(status=st)

    @client.event
    async def on_ready():
        clear()
        print(f"Aktif: {client.user}")
        print(f"Durum: {st.name}")
        print("Cikmak icin CTRL+C\n")

    try:
        await client.start(token)
    except asyncio.CancelledError:
        pass
    finally:
        if not client.is_closed():
            await client.close()


def menu():
    print("1) Sunucu Kopyalama")
    print("2) Orbs Gorevleri")
    print("3) Hesap Aktif")
    print("4) Token Ekle")
    print("5) Token Kaldir")
    print("0) Cikis")
    return input("\nSecim: ").strip()


def main():
    splash()
    while True:
        c = menu()
        if c == "0":
            break
        elif c == "4":
            add_token()
        elif c == "5":
            remove_token()
        elif c == "1":
            tok = pick_token()
            if tok:
                try:
                    s1 = int(input("1. Sunucu ID: ").strip())
                    s2 = int(input("2. Sunucu ID (Yetkili): ").strip())
                    asyncio.run(run_copy(tok, s1, s2))
                except ValueError:
                    print("ID sadece rakam olmali.")
                except Exception as exc:
                    print(f"Hata: {exc}")
        elif c == "2":
            tok = pick_token()
            if tok:
                try:
                    asyncio.run(run_orbs(tok))
                except Exception as exc:
                    print(f"Hata: {exc}")
        elif c == "3":
            tok = pick_token()
            if tok:
                m = input("1) Online  2) Idle  3) DND: ").strip()
                try:
                    asyncio.run(keep_online(tok, m))
                except KeyboardInterrupt:
                    print("\nDurduruldu.")
                except Exception as exc:
                    print(f"Hata: {exc}")
        else:
            print("Gecersiz secim.")
            time.sleep(0.4)
            continue

        input("\nDevam icin Enter...")
        print()


if __name__ == "__main__":
    main()
        category=parent,
                    position=pos,
                    topic=getattr(ch, "topic", None),
                    nsfw=bool(getattr(ch, "nsfw", False)),
                    slowmode_delay=getattr(ch, "slowmode_delay", 0) or 0,
                    reason="Sunucu kopyalama",
                )
                print(f"  f {ch_name}")
            elif isinstance(ch, discord.StageChannel) and hasattr(dst, "create_stage_channel"):
                await dst.create_stage_channel(
                    name=ch_name,
                    category=parent,
                    position=pos,
                    topic=getattr(ch, "topic", None),
                    reason="Sunucu kopyalama",
                )
                print(f"  y {ch_name}")
            else:
                await dst.create_text_channel(
                    name=ch_name,
                    category=parent,
                    position=pos,
                    reason="Sunucu kopyalama",
                )
                print(f"  # {ch_name}")
        except Exception as exc:
            print(f"  ! atlandi ({ch_name}): {exc}")

        await delay(0.45, 0.95)

    emojis = await get_emojis(src)
    print(f"\nEmojiler ({len(emojis)}):")
    for idx, em in enumerate(emojis, 1):
        ename = clean_str(getattr(em, "name", None), f"emoji_{idx}", 32)
        try:
            raw_img = await em.read()
            await dst.create_custom_emoji(
                name=ename,
                image=raw_img,
                reason="Emoji kopyalama",
            )
            print(f"  + :{ename}:")
        except Exception as exc:
            print(f"  ! :{ename}: ({exc})")
        await delay(0.55, 1.1)

    print("\nTamamlandi.")


async def run_copy(token: str, src_id: int, dst_id: int):
    client = discord.Client()

    @client.event
    async def on_ready():
        try:
            await copy_guild(client, src_id, dst_id)
        finally:
            await client.close()

    await client.start(token)


async def run_orbs(token: str):
    headers = discord_headers(token)
    async with aiohttp.ClientSession(headers=headers) as session:
        async with session.get(f"{DISCORD_API}/quests/@me") as r:
            if r.status != 200:
                body = await r.text()
                print(f"Gorev listesi alinamadi (HTTP {r.status}): {body[:160]}")
                return
            data = await r.json()

        quests = data.get("quests") if isinstance(data, dict) else data
        if not isinstance(quests, list) or not quests:
            print("Aktif gorev bulunamadi.")
            return

        for q in quests:
            qid = q.get("id")
            cfg = q.get("config") or {}
            title = (
                (cfg.get("messages") or {}).get("quest_name")
                or (cfg.get("application") or {}).get("name")
                or str(qid)
            )
            status = q.get("user_status") or {}
            if status.get("completed_at"):
                print(f"[tamam] {title}")
                continue

            print(f"\n[gorev] {title} ({qid})")
            if not status.get("enrolled_at"):
                async with session.post(f"{DISCORD_API}/quests/{qid}/enroll", json={}) as er:
                    if er.status in (200, 201, 204):
                        print("  kabul edildi")
                    else:
                        err_txt = await er.text()
                        print(f"  kabul hatasi ({er.status}): {err_txt[:120]}")
                        continue
                await delay(0.9, 1.6)

            tasks = ((cfg.get("task_config") or {}).get("tasks")) or {}
            vid_task = None
            for k in ("WATCH_VIDEO", "WATCH_VIDEO_ON_MOBILE"):
                if k in tasks:
                    vid_task = (k, tasks[k])
                    break

            if vid_task:
                tkey, tcfg = vid_task
                target_sec = int(tcfg.get("target", 60))
                prog_map = status.get("progress") or {}
                cur_sec = float(((prog_map.get(tkey) or {}).get("value")) or 0)
                print(f"  video ilerleme: {int(cur_sec)}/{target_sec}s")
                while cur_sec < target_sec:
                    cur_sec = min(float(target_sec), cur_sec + random.uniform(7.0, 13.0))
                    async with session.post(
                        f"{DISCORD_API}/quests/{qid}/video-progress",
                        json={"timestamp": round(cur_sec, 2)},
                    ) as pr:
                        if pr.status not in (200, 204):
                            ptxt = await pr.text()
                            print(f"  ilerleme yaniti ({pr.status}): {ptxt[:120]}")
                            break
                    print(f"  -> {int(cur_sec)}/{target_sec}s")
                    await delay(3.2, 5.5)
            else:
                task_names = ", ".join(tasks.keys()) if tasks else "bilinmiyor"
                print(f"  atlandi: gorev tipi ({task_names}) Termux uzerinden tamamlanamiyor.")


async def keep_online(token: str, mode: str):
    st_map = {"1": discord.Status.online, "2": discord.Status.idle, "3": discord.Status.dnd}
    st = st_map.get(mode, discord.Status.online)
    client = discord.Client(status=st)

    @client.event
    async def on_ready():
        clear()
        print(f"Aktif: {client.user}")
        print(f"Durum: {st.name}")
        print("Cikmak icin CTRL+C\n")

    try:
        await client.start(token)
    except asyncio.CancelledError:
        pass
    finally:
        if not client.is_closed():
            await client.close()


def menu():
    print("1) Sunucu Kopyalama")
    print("2) Orbs Gorevleri")
    print("3) Hesap Aktif")
    print("4) Token Ekle")
    print("5) Token Kaldir")
    print("0) Cikis")
    return input("\nSecim: ").strip()


def main():
    splash()
    while True:
        c = menu()
        if c == "0":
            break
        elif c == "4":
            add_token()
        elif c == "5":
            remove_token()
        elif c == "1":
            tok = pick_token()
            if tok:
                try:
                    s1 = int(input("1. Sunucu ID: ").strip())
                    s2 = int(input("2. Sunucu ID (Yetkili): ").strip())
                    asyncio.run(run_copy(tok, s1, s2))
                except ValueError:
                    print("ID sadece rakam olmali.")
                except Exception as exc:
                    print(f"Hata: {exc}")
        elif c == "2":
            tok = pick_token()
            if tok:
                try:
                    asyncio.run(run_orbs(tok))
                except Exception as exc:
                    print(f"Hata: {exc}")
        elif c == "3":
            tok = pick_token()
            if tok:
                m = input("1) Online  2) Idle  3) DND: ").strip()
                try:
                    asyncio.run(keep_online(tok, m))
                except KeyboardInterrupt:
                    print("\nDurduruldu.")
                except Exception as exc:
                    print(f"Hata: {exc}")
        else:
            print("Gecersiz secim.")
            time.sleep(0.4)
            continue

        input("\nDevam icin Enter...")
        print()


if __name__ == "__main__":
    main()
        category=parent,
                    position=pos,
                    topic=getattr(ch, "topic", None),
                    nsfw=bool(getattr(ch, "nsfw", False)),
                    slowmode_delay=getattr(ch, "slowmode_delay", 0) or 0,
                    reason="Sunucu kopyalama",
                )
                print(f"  f {ch_name}")
            elif isinstance(ch, discord.StageChannel) and hasattr(dst, "create_stage_channel"):
                await dst.create_stage_channel(
                    name=ch_name,
                    category=parent,
                    position=pos,
                    topic=getattr(ch, "topic", None),
                    reason="Sunucu kopyalama",
                )
                print(f"  y {ch_name}")
            else:
                await dst.create_text_channel(name=ch_name, category=parent, position=pos, reason="Sunucu kopyalama")
                print(f"  # {ch_name}")
        except Exception as exc:
            print(f"  ! atlandi ({ch_name}): {exc}")

        await delay(0.45, 0.95)

    emojis = await get_emojis(src)
    print(f"\nEmojiler ({len(emojis)}):")
    for idx, em in enumerate(emojis, 1):
        ename = clean_str(getattr(em, "name", None), f"emoji_{idx}", 32)
        try:
            raw_img = await em.read()
            await dst.create_custom_emoji(name=ename, image=raw_img, reason="Emoji kopyalama")
            print(f"  + :{ename}:")
        except Exception as exc:
            print(f"  ! :{ename}: ({exc})")
        await delay(0.55, 1.1)

    print("\nTamamlandi.")


async def run_copy(token: str, src_id: int, dst_id: int):
    client = discord.Client()

    @client.event
    async def on_ready():
        try:
            await copy_guild(client, src_id, dst_id)
        finally:
            await client.close()

    await client.start(token)


async def run_orbs(token: str):
    headers = discord_headers(token)
    async with aiohttp.ClientSession(headers=headers) as session:
        async with session.get(f"{DISCORD_API}/quests/@me") as r:
            if r.status != 200:
                body = await r.text()
                print(f"Gorev listesi alinamadi (HTTP {r.status}): {body[:160]}")
                return
            data = await r.json()

        quests = data.get("quests") if isinstance(data, dict) else data
        if not isinstance(quests, list) or not quests:
            print("Aktif gorev bulunamadi.")
            return

        for q in quests:
            qid = q.get("id")
            cfg = q.get("config") or {}
            title = (
                (cfg.get("messages") or {}).get("quest_name")
                or (cfg.get("application") or {}).get("name")
                or str(qid)
            )
            status = q.get("user_status") or {}
            if status.get("completed_at"):
                print(f"[tamam] {title}")
                continue

            print(f"\n[gorev] {title} ({qid})")
            if not status.get("enrolled_at"):
                async with session.post(f"{DISCORD_API}/quests/{qid}/enroll", json={}) as er:
                    if er.status in (200, 201, 204):
                        print("  kabul edildi")
                    else:
                        err_txt = await er.text()
                        print(f"  kabul hatasi ({er.status}): {err_txt[:120]}")
                        continue
                await delay(0.9, 1.6)

            tasks = ((cfg.get("task_config") or {}).get("tasks")) or {}
            vid_task = None
            for k in ("WATCH_VIDEO", "WATCH_VIDEO_ON_MOBILE"):
                if k in tasks:
                    vid_task = (k, tasks[k])
                    break

            if vid_task:
                tkey, tcfg = vid_task
                target_sec = int(tcfg.get("target", 60))
                prog_map = status.get("progress") or {}
                cur_sec = float(((prog_map.get(tkey) or {}).get("value")) or 0)
                print(f"  video ilerleme: {int(cur_sec)}/{target_sec}s")
                while cur_sec < target_sec:
                    cur_sec = min(float(target_sec), cur_sec + random.uniform(7.0, 13.0))
                    async with session.post(
                        f"{DISCORD_API}/quests/{qid}/video-progress",
                        json={"timestamp": round(cur_sec, 2)},
                    ) as pr:
                        if pr.status not in (200, 204):
                            ptxt = await pr.text()
                            print(f"  ilerleme yaniti ({pr.status}): {ptxt[:120]}")
                            break
                    print(f"  -> {int(cur_sec)}/{target_sec}s")
                    await delay(3.2, 5.5)
            else:
                task_names = ", ".join(tasks.keys()) if tasks else "bilinmiyor"
                print(f"  atlandi: gorev tipi ({task_names}) Termux uzerinden tamamlanamiyor.")


async def keep_online(token: str, mode: str):
    st_map = {"1": discord.Status.online, "2": discord.Status.idle, "3": discord.Status.dnd}
    st = st_map.get(mode, discord.Status.online)
    client = discord.Client(status=st)

    @client.event
    async def on_ready():
        clear()
        print(f"Aktif: {client.user}")
        print(f"Durum: {st.name}")
        print("Cikmak icin CTRL+C\n")

    try:
        await client.start(token)
    except asyncio.CancelledError:
        pass
    finally:
        if not client.is_closed():
            await client.close()


def menu():
    print("1) Sunucu Kopyalama")
    print("2) Orbs Gorevleri")
    print("3) Hesap Aktif")
    print("4) Token Ekle")
    print("5) Token Kaldir")
    print("0) Cikis")
    return input("\nSecim: ").strip()


def main():
    splash()
    while True:
        c = menu()
        if c == "0":
            break
        elif c == "4":
            add_token()
        elif c == "5":
            remove_token()
        elif c == "1":
            tok = pick_token()
            if tok:
                try:
                    s1 = int(input("1. Sunucu ID: ").strip())
                    s2 = int(input("2. Sunucu ID (Yetkili): ").strip())
                    asyncio.run(run_copy(tok, s1, s2))
                except ValueError:
                    print("ID sadece rakam olmali.")
                except Exception as exc:
                    print(f"Hata: {exc}")
        elif c == "2":
            tok = pick_token()
            if tok:
                try:
                    asyncio.run(run_orbs(tok))
                except Exception as exc:
                    print(f"Hata: {exc}")
        elif c == "3":
            tok = pick_token()
            if tok:
                m = input("1) Online  2) Idle  3) DND: ").strip()
                try:
                    asyncio.run(keep_online(tok, m))
                except KeyboardInterrupt:
                    print("\nDurduruldu.")
                except Exception as exc:
                    print(f"Hata: {exc}")
        else:
            print("Gecersiz secim.")
            time.sleep(0.4)
            continue

        input("\nDevam icin Enter...")
        print()


if __name__ == "__main__":
    main()
        category=parent,
                    position=pos,
                    topic=getattr(ch, "topic", None),
                    nsfw=bool(getattr(ch, "nsfw", False)),
                    slowmode_delay=getattr(ch, "slowmode_delay", 0) or 0,
                    reason="Sunucu kopyalama",
                )
                print(f"  f {ch_name}")
            elif isinstance(ch, discord.StageChannel) and hasattr(dst, "create_stage_channel"):
                await dst.create_stage_channel(
                    name=ch_name,
                    category=parent,
                    position=pos,
                    topic=getattr(ch, "topic", None),
                    reason="Sunucu kopyalama",
                )
                print(f"  y {ch_name}")
            else:
                await dst.create_text_channel(name=ch_name, category=parent, position=pos, reason="Sunucu kopyalama")
                print(f"  # {ch_name}")
        except Exception as exc:
            print(f"  ! atlandi ({ch_name}): {exc}")

        await delay(0.45, 0.95)

    emojis = await get_emojis(src)
    print(f"\nEmojiler ({len(emojis)}):")
    for idx, em in enumerate(emojis, 1):
        ename = clean_str(getattr(em, "name", None), f"emoji_{idx}", 32)
        try:
            raw_img = await em.read()
            await dst.create_custom_emoji(name=ename, image=raw_img, reason="Emoji kopyalama")
            print(f"  + :{ename}:")
        except Exception as exc:
            print(f"  ! :{ename}: ({exc})")
        await delay(0.55, 1.1)

    print("\nTamamlandi.")


async def run_copy(token: str, src_id: int, dst_id: int):
    client = discord.Client()

    @client.event
    async def on_ready():
        try:
            await copy_guild(client, src_id, dst_id)
        finally:
            await client.close()

    await client.start(token)


async def run_orbs(token: str):
    headers = discord_headers(token)
    async with aiohttp.ClientSession(headers=headers) as session:
        async with session.get(f"{DISCORD_API}/quests/@me") as r:
            if r.status != 200:
                body = await r.text()
                print(f"Gorev listesi alinamadi (HTTP {r.status}): {body[:160]}")
                return
            data = await r.json()

        quests = data.get("quests") if isinstance(data, dict) else data
        if not isinstance(quests, list) or not quests:
            print("Aktif gorev bulunamadi.")
            return

        for q in quests:
            qid = q.get("id")
            cfg = q.get("config") or {}
            title = (
                (cfg.get("messages") or {}).get("quest_name")
                or (cfg.get("application") or {}).get("name")
                or str(qid)
            )
            status = q.get("user_status") or {}
            if status.get("completed_at"):
                print(f"[tamam] {title}")
                continue

            print(f"\n[gorev] {title} ({qid})")
            if not status.get("enrolled_at"):
                async with session.post(f"{DISCORD_API}/quests/{qid}/enroll", json={}) as er:
                    if er.status in (200, 201, 204):
                        print("  kabul edildi")
                    else:
                        err_txt = await er.text()
                        print(f"  kabul hatasi ({er.status}): {err_txt[:120]}")
                        continue
                await delay(0.9, 1.6)

            tasks = ((cfg.get("task_config") or {}).get("tasks")) or {}
            vid_task = None
            for k in ("WATCH_VIDEO", "WATCH_VIDEO_ON_MOBILE"):
                if k in tasks:
                    vid_task = (k, tasks[k])
                    break

            if vid_task:
                tkey, tcfg = vid_task
                target_sec = int(tcfg.get("target", 60))
                prog_map = status.get("progress") or {}
                cur_sec = float(((prog_map.get(tkey) or {}).get("value")) or 0)
                print(f"  video ilerleme: {int(cur_sec)}/{target_sec}s")
                while cur_sec < target_sec:
                    cur_sec = min(float(target_sec), cur_sec + random.uniform(7.0, 13.0))
                    async with session.post(
                        f"{DISCORD_API}/quests/{qid}/video-progress",
                        json={"timestamp": round(cur_sec, 2)},
                    ) as pr:
                        if pr.status not in (200, 204):
                            ptxt = await pr.text()
                            print(f"  ilerleme yaniti ({pr.status}): {ptxt[:120]}")
                            break
                    print(f"  -> {int(cur_sec)}/{target_sec}s")
                    await delay(3.2, 5.5)
            else:
                task_names = ", ".join(tasks.keys()) if tasks else "bilinmiyor"
                print(f"  atlandi: gorev tipi ({task_names}) Termux uzerinden tamamlanamiyor.")


async def keep_online(token: str, mode: str):
    st_map = {"1": discord.Status.online, "2": discord.Status.idle, "3": discord.Status.dnd}
    st = st_map.get(mode, discord.Status.online)
    client = discord.Client(status=st)

    @client.event
    async def on_ready():
        clear()
        print(f"Aktif: {client.user}")
        print(f"Durum: {st.name}")
        print("Cikmak icin CTRL+C\n")

    try:
        await client.start(token)
    except asyncio.CancelledError:
        pass
    finally:
        if not client.is_closed():
            await client.close()


def menu():
    print("1) Sunucu Kopyalama")
    print("2) Orbs Gorevleri")
    print("3) Hesap Aktif")
    print("4) Token Ekle")
    print("5) Token Kaldir")
    print("0) Cikis")
    return input("\nSecim: ").strip()


def main():
    splash()
    while True:
        c = menu()
        if c == "0":
            break
        elif c == "4":
            add_token()
        elif c == "5":
            remove_token()
        elif c == "1":
            tok = pick_token()
            if tok:
                try:
                    s1 = int(input("1. Sunucu ID: ").strip())
                    s2 = int(input("2. Sunucu ID (Yetkili): ").strip())
                    asyncio.run(run_copy(tok, s1, s2))
                except ValueError:
                    print("ID sadece rakam olmali.")
                except Exception as exc:
                    print(f"Hata: {exc}")
        elif c == "2":
            tok = pick_token()
            if tok:
                try:
                    asyncio.run(run_orbs(tok))
                except Exception as exc:
                    print(f"Hata: {exc}")
        elif c == "3":
            tok = pick_token()
            if tok:
                m = input("1) Online  2) Idle  3) DND: ").strip()
                try:
                    asyncio.run(keep_online(tok, m))
                except KeyboardInterrupt:
                    print("\nDurduruldu.")
                except Exception as exc:
                    print(f"Hata: {exc}")
        else:
            print("Gecersiz secim.")
            time.sleep(0.4)
            continue

        input("\nDevam icin Enter...")
        print()


if __name__ == "__main__":
    main()
        category=parent,
                    position=pos,
                    topic=getattr(ch, "topic", None),
                    nsfw=bool(getattr(ch, "nsfw", False)),
                    slowmode_delay=getattr(ch, "slowmode_delay", 0) or 0,
                    reason="Sunucu kopyalama",
                )
                print(f"  f {ch_name}")
            elif isinstance(ch, discord.StageChannel) and hasattr(dst, "create_stage_channel"):
                await dst.create_stage_channel(
                    name=ch_name,
                    category=parent,
                    position=pos,
                    topic=getattr(ch, "topic", None),
                    reason="Sunucu kopyalama",
                )
                print(f"  y {ch_name}")
            else:
                await dst.create_text_channel(name=ch_name, category=parent, position=pos, reason="Sunucu kopyalama")
                print(f"  # {ch_name}")
        except Exception as exc:
            print(f"  ! atlandi ({ch_name}): {exc}")

        await delay(0.45, 0.95)

    emojis = await get_emojis(src)
    print(f"\nEmojiler ({len(emojis)}):")
    for idx, em in enumerate(emojis, 1):
        ename = clean_str(getattr(em, "name", None), f"emoji_{idx}", 32)
        try:
            raw_img = await em.read()
            await dst.create_custom_emoji(name=ename, image=raw_img, reason="Emoji kopyalama")
            print(f"  + :{ename}:")
        except Exception as exc:
            print(f"  ! :{ename}: ({exc})")
        await delay(0.55, 1.1)

    print("\nTamamlandi.")


async def run_copy(token: str, src_id: int, dst_id: int):
    client = discord.Client()

    @client.event
    async def on_ready():
        try:
            await copy_guild(client, src_id, dst_id)
        finally:
            await client.close()

    await client.start(token)


async def run_orbs(token: str):
    headers = discord_headers(token)
    async with aiohttp.ClientSession(headers=headers) as session:
        async with session.get(f"{DISCORD_API}/quests/@me") as r:
            if r.status != 200:
                body = await r.text()
                print(f"Gorev listesi alinamadi (HTTP {r.status}): {body[:160]}")
                return
            data = await r.json()

        quests = data.get("quests") if isinstance(data, dict) else data
        if not isinstance(quests, list) or not quests:
            print("Aktif gorev bulunamadi.")
            return

        for q in quests:
            qid = q.get("id")
            cfg = q.get("config") or {}
            title = (
                (cfg.get("messages") or {}).get("quest_name")
                or (cfg.get("application") or {}).get("name")
                or str(qid)
            )
            status = q.get("user_status") or {}
            if status.get("completed_at"):
                print(f"[tamam] {title}")
                continue

            print(f"\n[gorev] {title} ({qid})")
            if not status.get("enrolled_at"):
                async with session.post(f"{DISCORD_API}/quests/{qid}/enroll", json={}) as er:
                    if er.status in (200, 201, 204):
                        print("  kabul edildi")
                    else:
                        err_txt = await er.text()
                        print(f"  kabul hatasi ({er.status}): {err_txt[:120]}")
                        continue
                await delay(0.9, 1.6)

            tasks = ((cfg.get("task_config") or {}).get("tasks")) or {}
            vid_task = None
            for k in ("WATCH_VIDEO", "WATCH_VIDEO_ON_MOBILE"):
                if k in tasks:
                    vid_task = (k, tasks[k])
                    break

            if vid_task:
                tkey, tcfg = vid_task
                target_sec = int(tcfg.get("target", 60))
                prog_map = status.get("progress") or {}
                cur_sec = float(((prog_map.get(tkey) or {}).get("value")) or 0)
                print(f"  video ilerleme: {int(cur_sec)}/{target_sec}s")
                while cur_sec < target_sec:
                    cur_sec = min(float(target_sec), cur_sec + random.uniform(7.0, 13.0))
                    async with session.post(
                        f"{DISCORD_API}/quests/{qid}/video-progress",
                        json={"timestamp": round(cur_sec, 2)},
                    ) as pr:
                        if pr.status not in (200, 204):
                            ptxt = await pr.text()
                            print(f"  ilerleme yaniti ({pr.status}): {ptxt[:120]}")
                            break
                    print(f"  -> {int(cur_sec)}/{target_sec}s")
                    await delay(3.2, 5.5)
            else:
                task_names = ", ".join(tasks.keys()) if tasks else "bilinmiyor"
                print(f"  atlandi: gorev tipi ({task_names}) Termux uzerinden tamamlanamiyor.")


async def keep_online(token: str, mode: str):
    st_map = {"1": discord.Status.online, "2": discord.Status.idle, "3": discord.Status.dnd}
    st = st_map.get(mode, discord.Status.online)
    client = discord.Client(status=st)

    @client.event
    async def on_ready():
        clear()
        print(f"Aktif: {client.user}")
        print(f"Durum: {st.name}")
        print("Cikmak icin CTRL+C\n")

    try:
        await client.start(token)
    except asyncio.CancelledError:
        pass
    finally:
        if not client.is_closed():
            await client.close()


def menu():
    print("1) Sunucu Kopyalama")
    print("2) Orbs Gorevleri")
    print("3) Hesap Aktif")
    print("4) Token Ekle")
    print("5) Token Kaldir")
    print("0) Cikis")
    return input("\nSecim: ").strip()


def main():
    splash()
    while True:
        c = menu()
        if c == "0":
            break
        elif c == "4":
            add_token()
        elif c == "5":
            remove_token()
        elif c == "1":
            tok = pick_token()
            if tok:
                try:
                    s1 = int(input("1. Sunucu ID: ").strip())
                    s2 = int(input("2. Sunucu ID (Yetkili): ").strip())
                    asyncio.run(run_copy(tok, s1, s2))
                except ValueError:
                    print("ID sadece rakam olmali.")
                except Exception as exc:
                    print(f"Hata: {exc}")
        elif c == "2":
            tok = pick_token()
            if tok:
                try:
                    asyncio.run(run_orbs(tok))
                except Exception as exc:
                    print(f"Hata: {exc}")
        elif c == "3":
            tok = pick_token()
            if tok:
                m = input("1) Online  2) Idle  3) DND: ").strip()
                try:
                    asyncio.run(keep_online(tok, m))
                except KeyboardInterrupt:
                    print("\nDurduruldu.")
                except Exception as exc:
                    print(f"Hata: {exc}")
        else:
            print("Gecersiz secim.")
            time.sleep(0.4)
            continue

        input("\nDevam icin Enter...")
        print()


if __name__ == "__main__":
    main()
, start=1):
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
