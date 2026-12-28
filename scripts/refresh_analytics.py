"""Generate a self-contained profile analytics SVG from public GitHub data."""
import collections
import datetime
import html
import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

OWNER = "ltompson"
BASE = "https://api.github.com"
OUT = Path("assets/analytics.svg")
COLORS = ["#5ed7ef", "#a78bfa", "#57d8a0", "#f3be66", "#ed87ae", "#8ca5f7"]

def api(path):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "ltompson-profile-analytics", "X-GitHub-Api-Version": "2022-11-28"}
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(BASE + path, headers=headers), timeout=30) as response:
        return json.load(response)

def collect():
    repos = []
    page = 1
    while True:
        batch = api(f"/users/{OWNER}/repos?type=owner&per_page=100&page={page}")
        repos.extend(r for r in batch if not r["private"] and not r["fork"] and r["name"] != OWNER)
        if len(batch) < 100:
            break
        page += 1
    languages = collections.Counter()
    for repo in repos:
        languages.update(api(f"/repos/{OWNER}/{urllib.parse.quote(repo['name'], safe='')}/languages"))
    q = urllib.parse.urlencode({"q": f"author:{OWNER} is:pr is:merged is:public", "per_page": 1})
    search = api("/search/issues?" + q)
    if search.get("incomplete_results"):
        raise RuntimeError("Incomplete pull request search; keeping previous snapshot.")
    return {"repos":len(repos),"stars":sum(r["stargazers_count"] for r in repos),"forks":sum(r["forks_count"] for r in repos),"merged":search["total_count"],"languages":dict(languages),"date":datetime.datetime.now(datetime.timezone.utc).date().isoformat()}

def svg(d):
    lines = ['<svg xmlns="http://www.w3.org/2000/svg" width="840" height="440" viewBox="0 0 840 440" role="img" aria-labelledby="title desc">','<title id="title">Atividade pública no GitHub</title>','<desc id="desc">Repositórios públicos de projetos, estrelas, forks, pull requests integrados e volume de código por linguagem.</desc>','<rect width="840" height="440" rx="22" fill="#0c1425" stroke="#263a55"/>']
    def label(x,y,s,size=15,fill="#b5c7de",weight=400):
        lines.append(f'<text x="{x}" y="{y}" fill="{fill}" font-family="system-ui,Segoe UI,sans-serif" font-size="{size}" font-weight="{weight}">{html.escape(str(s))}</text>')
    label(28,44,"ATIVIDADE PÚBLICA NO GITHUB",22,"#eef5ff",700)
    label(28,70,"Projetos públicos próprios · exclui forks e repositório do perfil",14)
    for i,(name,value) in enumerate([("REPOSITÓRIOS",d["repos"]),("ESTRELAS",d["stars"]),("FORKS",d["forks"]),("PRs INTEGRADOS",d["merged"])]):
        x=28+i*198
        lines.append(f'<rect x="{x}" y="92" width="186" height="92" rx="12" fill="#18253c" stroke="#2c3b55"/>')
        label(x+16,121,name,12,"#92a9c9",600)
        label(x+16,162,value,30,COLORS[i],700)
    label(28,221,"Linguagens por volume de código",19,"#eef5ff",700)
    total=sum(d["languages"].values())
    if total:
        langs=sorted(d["languages"].items(),key=lambda x:-x[1])[:6]
        for i,(name,n) in enumerate(langs):
            y=241+i*24
            ratio=n/total
            label(28,y+15,name,13)
            lines.append(f'<rect x="196" y="{y}" width="480" height="14" rx="7" fill="#25334a"/>')
            lines.append(f'<rect x="196" y="{y}" width="{max(1,480*ratio):.2f}" height="14" rx="7" fill="{COLORS[i]}"/>')
            label(695,y+14,f"{ratio*100:.1f}%",13)
    else:
        label(28,260,"A distribuição de linguagens aparecerá após a primeira atualização.",14)
    label(28,417,"Atualizado "+d["date"]+" · GitHub REST API · somente dados públicos",12,"#8398b5")
    lines.append('</svg>')
    return "\n".join(lines)

if __name__ == "__main__":
    data=json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv)>1 else collect()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(svg(data), encoding="utf-8")
