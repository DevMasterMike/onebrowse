#!/usr/bin/env python3
"""Build the OneBrowse website into marketing/site/docs/.

    python3 marketing/site/build_site.py [--issues-url URL] [--app-store-url URL] [--out DIR]

Four static pages and nothing else: a front page made of the store's own pictures, the
Privacy Policy and the Terms lifted out of LegalView.swift so that the site can never say
anything else than the app, and a support page. No script, no cookie, no file from anybody
else. Hosted on GitHub Pages from the docs/ folder of the main branch; see deploy.sh.
"""
import argparse
import html
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
LEGAL = os.path.join(ROOT, "OneBrowse/Views/LegalView.swift")
CONTACT = os.path.join(ROOT, "OneBrowse/Support/ContactMail.swift")
ICON = os.path.join(ROOT, "marketing/icon/AppIcon-1024.png")
PICTURES = os.path.join(ROOT, "marketing/site/pictures")


# MARK: - The legal text, from the app

def read(path):
    with open(path) as handle:
        return handle.read()


def contact_address():
    return re.search(r'static let address = "([^"]+)"', read(CONTACT)).group(1)


def legal_sections(name):
    """The (heading, body) pairs of `static let <name>` in LegalView.swift."""
    source = read(LEGAL)
    updated = re.search(r'static let lastUpdated = "([^"]+)"', source).group(1)
    start = source.index(f"static let {name}: [(heading: String, body: String)] = [")
    block = source[start:source.index("\n    ]", start)]
    pairs = re.findall(r'\("((?:[^"\\]|\\.)*)",\s*"((?:[^"\\]|\\.)*)"\)', block)
    if len(pairs) != len(re.findall(r'^        \("', block, flags=re.M)):
        sys.exit(f"{name}: some sections of LegalView.swift could not be read")

    def plain(text):
        text = text.replace('\\"', '"').replace("\\n", "\n").replace("\\(contact)", contact_address())
        if "\\" in text:
            sys.exit(f"{name}: something in LegalView.swift is not understood: {text[:80]}")
        return text

    return updated, [(plain(h), plain(b)) for h, b in pairs]


def words(text):
    """A line of the app's text, with its links and its bold parts."""
    out = html.escape(text, quote=False)
    out = re.sub(r"\[([^\]]+)\]\((https://[^)\s]+)\)", r'<a href="\2">\1</a>', out)
    out = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", out)
    return re.sub(r"([\w.+-]+@[\w-]+(?:\.[\w-]+)+)", r'<a href="mailto:\1">\1</a>', out)


def body_html(body):
    out, items = [], []

    def close_list():
        if items:
            out.append("<ul>" + "".join(items) + "</ul>")
            items.clear()

    for line in body.split("\n"):
        if line.startswith("• "):
            items.append(f"<li>{words(line[2:])}</li>")
        elif line.strip():
            close_list()
            out.append(f"<p>{words(line)}</p>")
    close_list()
    return "\n".join(out)


def legal_page(name, title, more=()):
    updated, sections = legal_sections(name)
    parts = [f"<h1>{html.escape(title)}</h1>", f'<p class="since">In force from {html.escape(updated)}</p>']
    for heading, body in [*sections, *more]:
        if heading:
            parts.append(f"<h2>{html.escape(heading, quote=False)}</h2>")
        parts.append(body_html(body))
    return "\n".join(parts)


# What is true of the website and not of the app. It stands under the app's own policy.
ABOUT_THE_SITE = [("This website", "GitHub hosts this website and records visitors’ IP addresses for security, under its own "
                   "privacy policy. We add no cookies, no analytics and nothing from anybody else to it.")]


# MARK: - Pages

def shell(title, body, description, kind):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(description)}">
<meta name="color-scheme" content="light dark">
<link rel="icon" href="img/icon.png">
<link rel="apple-touch-icon" href="img/icon.png">
<link rel="stylesheet" href="style.css">
</head>
<body class="{kind}">
<a class="skip" href="#main">To the text</a>
<header><a class="name" href="./"><img src="img/icon.png" width="34" height="34" alt="">OneBrowse</a>
<nav aria-label="Pages"><a href="support.html">Support</a><a href="privacy.html">Privacy</a><a href="terms.html">Terms</a></nav></header>
<main id="main">
{body}
</main>
<footer><p>Made by Michael Berinshteyn and Bryson Mazur in Erie, Pennsylvania.</p>
<p><a href="support.html">Support</a> <a href="privacy.html">Privacy Policy</a> <a href="terms.html">Terms of Service</a></p></footer>
</body>
</html>
"""


# Ground, heading, text, picture, what is on it, and how it stands there, for each poster of the front page. A "phone" runs off
# the poster at its foot, one that is "lying" is seen whole, and a "piece" is cut out of a screen. make_pictures.py cuts them.
POSTERS = [
    ("blue", "Websites that act like apps",
     "OneBrowse is a web browser for iPhone, iPad and Mac. Pin a site and one tap opens it on the whole screen, with ads, "
     "pop-ups and trackers blocked.", "apps", "The Apps screen: ten websites as icons, and two videos waiting to be finished", "phone"),
    ("amber", "Blocks ads while you watch",
     "Windows you did not ask for do not open. If a page stops working, pause the blocking on that one site.",
     "adverts", "The page of an old film, with boxes of advertising over it on one side and without them on the other", "phone"),
    ("white", "Your film waits where you left it",
     "Leave a video on a pinned site halfway, and it waits on the first screen at the minute where you stopped. "
     "Movies and shows wait there with their own covers.",
     "films", "A video on the Apps screen with three minutes to go", "lying"),
    ("night", "Videos get the whole screen",
     "With playback speed, a sleep timer and AirPlay, on a screen of their own.",
     "film", "A Trip to the Moon, on the whole screen of an iPhone held sideways", "lying"),
    ("blue", "No to cookie banners",
     "Where a site offers “reject”, the app presses it for you.",
     "cookies", "A cookie notice that is answered with Reject All", "piece"),
    ("amber", "A full browser with tabs",
     "Tabs, private tabs, a reader, favorites, history and downloads.",
     "browser", "Four open tabs in Browse", "phone"),
]

# What somebody wants to know before they try it. Said straight, also where the answer is no.
FACTS = [
    ("What it costs", "Nothing. There are no ads in it, no subscription and nothing to buy."),
    ("What reaches us", "Nothing, unless you write to us. The app has no server of its own and needs no account."),
    ("What it can’t do", "Some ads are part of a page and still appear. Passkeys do not work in it; sites can ask for a password instead."),
    ("Where it runs", "On iPhone and iPad with iOS 17 or later, on both screens of iPhone Duo, and on a Mac with macOS 14 or later."),
]


def measures(name):
    """Its size, so that the page does not jump when it arrives."""
    said = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", os.path.join(PICTURES, name + ".jpg")], check=True, capture_output=True, text=True).stdout
    w, h = (int(v) for v in re.findall(r"pixel(?:Width|Height): (\d+)", said))
    return f'width="{w}" height="{h}"'


def front(app_store_url):
    posters = []
    for number, (ground, heading, text, picture, says, shape) in enumerate(POSTERS):
        level = "h1" if number == 0 else "h2"
        get = f'\n<a class="get" href="{html.escape(app_store_url)}">Get it on the App Store</a>' if number == 0 else ""
        posters.append(f"""<section class="poster {ground}">
<div><{level}>{html.escape(heading, quote=False)}</{level}>
<p>{html.escape(text, quote=False)}</p>{get}</div>
<img class="{shape}" src="img/{picture}.jpg" {measures(picture)} alt="{html.escape(says)}"{'' if number == 0 else ' loading="lazy"'}>
</section>""")
    facts = "\n".join(f"<div><dt>{html.escape(q, quote=False)}</dt><dd>{html.escape(a, quote=False)}</dd></div>" for q, a in FACTS)
    body = "\n".join(posters) + f"""
<section class="facts"><h2>Before you try it</h2>
<dl>
{facts}
</dl>
<a class="get" href="{html.escape(app_store_url)}">Get it on the App Store</a></section>"""
    return shell("OneBrowse: websites that act like apps", body,
                 "A web browser for iPhone, iPad and Mac. Pin a site and it opens like an app, with ads, pop-ups and trackers blocked.",
                 "front")


QUESTIONS = [
    ("A site does not work properly",
     "Open it, tap the shield and choose **Pause on This Site**. It then opens as in any other browser, and everything else stays as it was."),
    ("I still see ads",
     "Some ads are part of a page and look like the rest of it. Tap the shield and choose a higher level, or **Hide Something** and then the part that should go."),
    ("A link on a pinned site does not open",
     "**Site Lock** keeps a pinned site on its own address. The note at the foot of the page opens such a link in Browse, and the shield has the switch."),
    ("A video does not start",
     "Tap it once more: on many sites the first tap belongs to an ad, which the app holds back. If it stays black, pause the blocking on that site and write to us."),
    ("My TV plays only the sound",
     "Use the AirPlay button on the video’s own screen, not the one in Control Center. Some sites build their video in a way AirPlay can’t carry; the app tells you, and Screen Mirroring still works."),
    ("A video does not come back where I left it",
     "That works for videos of five minutes or more on sites that are on your Apps, also when you open them in Browse. A private tab remembers nothing."),
    ("My sites are not on my other device",
     "Sign in with Apple on both, in **Settings** under **Your Sites on Every Device**, with the same Apple Account. The first time can take a few minutes."),
    ("A site asks for a passkey",
     "Passkeys do not work in this browser. In **Settings**, **Advanced**, **Signing In** the app can ask sites for a password instead."),
    ("How do I delete everything?",
     "In **Settings**, **Your Sites on Every Device**, choose **Delete Account and All Data**. Without an account, deleting the app from an iPhone or iPad deletes all it kept. On a Mac, first remove your sites and favorites and use **Settings**, **Advanced**, **Your Data**."),
    ("Why the high age rating?",
     "Every app that can open the whole web gets one. OneBrowse itself brings no content."),
]


def support(contact, issues_url):
    questions = "\n".join(f"<details><summary>{html.escape(q, quote=False)}</summary><p>{words(a)}</p></details>" for q, a in QUESTIONS)
    tracker = (f'\n<p>You can also write it down in public, on <a href="{html.escape(issues_url)}">the project’s list of problems</a>. '
               "Everybody can read what stands there, so leave out what is private.</p>") if issues_url else ""
    body = f"""<h1>Support</h1>
<p class="lead">Two people make OneBrowse, and we read everything that comes in.</p>
<h2>Report a problem</h2>
<p>Open the site, tap the shield, then <strong>Report a Problem</strong>. The app writes an email to us with the site’s name, your settings and what was blocked there. You see it first and can change it, and nothing is sent unless you send it.</p>
<h2>Write to us</h2>
<p><a href="mailto:{contact}">{contact}</a></p>{tracker}
<h2>Common questions</h2>
{questions}
<h2>In our pictures</h2>
<p>The websites in our App Store pictures are made up. The films are <cite>A Trip to the Moon</cite> by Georges Méliès, from 1902, and deep-sea footage courtesy of NOAA Ocean Exploration, which has nothing to do with this app.</p>"""
    return shell("OneBrowse: support", body, "Help with OneBrowse: report a problem from inside the app, or write to us.", "text")


def picture(source, target, width):
    subprocess.run(["sips", "-Z", str(width), source, "--out", target], check=True, capture_output=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--issues-url", default="")
    parser.add_argument("--app-store-url", default="https://apps.apple.com/app/id6808476200")
    parser.add_argument("--out", default=os.path.join(HERE, "docs"))
    args = parser.parse_args()

    images = os.path.join(args.out, "img")
    shutil.rmtree(args.out, ignore_errors=True)
    os.makedirs(images)
    picture(ICON, os.path.join(images, "icon.png"), 256)
    for name in sorted({p[3] for p in POSTERS}):
        shutil.copy(os.path.join(PICTURES, name + ".jpg"), images)

    contact = contact_address()
    pages = {
        "index.html": front(args.app_store_url),
        "support.html": support(contact, args.issues_url),
        "privacy.html": shell("OneBrowse: Privacy Policy", legal_page("privacy", "Privacy Policy", ABOUT_THE_SITE),
                              "What OneBrowse keeps on your device, what it fetches, and what reaches us when you write.", "text"),
        "terms.html": shell("OneBrowse: Terms of Service", legal_page("terms", "Terms of Service"),
                            "The Terms of Service of OneBrowse.", "text"),
    }
    for name, content in pages.items():
        with open(os.path.join(args.out, name), "w") as handle:
            handle.write(content)
    shutil.copy(os.path.join(HERE, "style.css"), args.out)
    # Plain files, served as they are: no Jekyll pass.
    open(os.path.join(args.out, ".nojekyll"), "w").close()
    print(f"built {len(pages)} pages into {args.out}")


if __name__ == "__main__":
    main()
