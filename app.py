"""
Exhibit A — Archive Hunter (web version)
Run locally:  streamlit run app.py
"""

import html
import os
import random
import re
import urllib.parse

import streamlit as st

import importlib

import sources

APP_CODE_VERSION = 108
if getattr(sources, "CODE_VERSION", None) != APP_CODE_VERSION:
    # Streamlit Cloud can keep an old copy of sources.py in memory after an update.
    sources = importlib.reload(sources)
import catalog
if getattr(catalog, "CATALOG_VERSION", None) != APP_CODE_VERSION:
    catalog = importlib.reload(catalog)   # same stale-module problem for catalog.py
import dossier as dossier_mod
import explainers
import extras
import geo
import redactions
import newsday
import translate as tr
for _m in (dossier_mod, explainers, extras, geo, newsday, redactions, tr):
    if getattr(_m, "MODULE_VERSION", None) != APP_CODE_VERSION:
        importlib.reload(_m)

from sources import (BROWSER_ONLY, SOURCES, TEST_QUERIES, diagnose_cia, find_passages, saved_copy_url, search_gwu,
                     pdb_on_this_day, search_all, search_cia, search_pdb, search_ucsf, top_secret_pool)
from catalog import ANCIENT, CATEGORIES, CORPORATE, EXHIBITS, PICKS, TEASERS, UFO_EYEWITNESS, UFO_HOOKS, UFO_PICTURES, UFO_VISUAL_HOOKS, UFO_NEW_FEATURED, UFO_CODE_HOOKS, met_gallery, met_image
from dossier import folder_files, ident_from_url, is_cia_ident, load_dossier, redaction_estimate
import streamlit.components.v1 as components

# ── Desktop or phone layout: picked from the screen width the browser reports (or ?view=desktop / ?view=phone) ──
_view = st.query_params.get("view")
if _view in ("desktop", "phone"):
    st.session_state["view_pref"] = _view
WIDE_AT = 1100
WIDE = st.session_state.get("view_pref") == "desktop" or (
    st.session_state.get("view_pref") is None and (st.session_state.get("screen_w") or 0) >= WIDE_AT)
st.set_page_config(page_title="Archive Hunter", page_icon="🗂️", layout="wide" if WIDE else "centered")

st.markdown("""
<style>
.block-container{padding-top:5rem;max-width:760px}
.eyebrow{font:700 .72rem 'Courier New',monospace;letter-spacing:.18em;color:#c4544a;text-transform:uppercase}
.brand-link,.brand-link:hover{text-decoration:none!important}
.brand{font:700 2rem/1.1 'Courier New',monospace;color:#c8a96e;margin:.1rem 0 .2rem}
.src{font:700 .7rem 'Courier New',monospace;letter-spacing:.08em;text-transform:uppercase;color:#c8a96e}
.meta{font-size:.8rem;opacity:.65}
.res-title a{font-weight:600;font-size:1.02rem;text-decoration:none}
.snip{font-size:.88rem;opacity:.8;margin-top:.15rem}
.passage{font-size:.9rem;line-height:1.5;border-left:3px solid #c8a96e;padding:.35rem .7rem;margin:.45rem 0;
         background:rgba(200,169,110,.07);border-radius:0 4px 4px 0}
.passage mark{background:#c8a96e;color:#111;padding:0 2px;border-radius:2px}
.pg{font:700 .7rem 'Courier New',monospace;opacity:.6}
.ver{font:.72rem 'Courier New',monospace;opacity:.45;margin:1.2rem 0 .4rem;text-align:center}
.tagline{font-family:Georgia,'Times New Roman',serif;font-size:.98rem;line-height:1.4;color:#e6d6b8;margin:.2rem 0 .4rem;max-width:44rem}
.agencies{display:flex;flex-wrap:wrap;gap:5px;margin:0 0 .9rem}
.agencies span{font:700 .62rem 'Courier New',monospace;letter-spacing:.08em;text-transform:uppercase;color:#c8a96e;
               border:1px solid rgba(200,169,110,.35);border-radius:3px;padding:2px 6px}
.q-label{font:700 .7rem 'Courier New',monospace;letter-spacing:.1em;color:#c8a96e;margin:.2rem 0 .3rem}
.ts-head{display:flex;align-items:center;gap:.6rem;margin:.2rem 0 .4rem}
.ts-head b{font:700 .72rem 'Courier New',monospace;letter-spacing:.2em;color:#c4544a;white-space:nowrap}
.ts-head span{font-size:.75rem;opacity:.55}
.ts-intro{border-top:2px solid #c4544a;margin:1.6rem 0 .2rem;padding-top:.8rem}
.ts-kicker{font:700 .72rem 'Courier New',monospace;letter-spacing:.18em;color:#c4544a}
.ts-title-big{font-family:Georgia,serif;font-size:1.45rem;color:#f3e6c8;margin:.15rem 0 .3rem}
.ts-blurb{font-size:.92rem;line-height:1.45;color:#e1d6bd;opacity:.9}
.ts-strip{display:flex;gap:10px;overflow-x:auto;scroll-snap-type:x mandatory;padding:2px 2px 10px;
          -webkit-overflow-scrolling:touch;scrollbar-width:thin}
.ts-card{flex:0 0 190px;scroll-snap-align:start;position:relative;display:flex;flex-direction:column;
         background:#1b1a15;border:1px solid #3a3528;border-radius:6px;overflow:hidden;
         text-decoration:none!important;color:#ebe8de!important}
.ts-card:hover{border-color:#c8a96e}
.ts-img{height:120px;background:#2a2720 center/cover no-repeat;position:relative}
.ts-img.folder{background:linear-gradient(135deg,#3b3324,#5a4b2e);display:flex;align-items:center;
               justify-content:center;font:700 .65rem 'Courier New',monospace;letter-spacing:.2em;color:#d9c79c}
.ts-stamp{position:absolute;top:10px;right:-6px;transform:rotate(8deg);border:2px solid #d0473b;color:#e2564a;
          background:rgba(20,10,8,.75);font:700 .62rem 'Courier New',monospace;letter-spacing:.14em;padding:2px 7px}
.ts-body{padding:.5rem .6rem .6rem;display:flex;flex-direction:column;gap:.2rem}
.ts-src{font:700 .6rem 'Courier New',monospace;letter-spacing:.1em;text-transform:uppercase;color:#c8a96e}
.ts-title{font-size:.8rem;line-height:1.3;display:-webkit-box;-webkit-line-clamp:4;-webkit-box-orient:vertical;overflow:hidden}
.st-key-popular{margin:.1rem 0 .4rem;gap:.1rem}
.st-key-popular [data-testid="stButtonGroup"]>div{flex-wrap:nowrap!important;overflow-x:auto;scrollbar-width:none;padding-bottom:2px}
.st-key-popular [data-testid="stButtonGroup"]>div::-webkit-scrollbar{display:none}
.st-key-popular button{flex:none!important;white-space:nowrap}
.st-key-popular button{min-height:0!important;padding:.05rem .55rem!important}
.st-key-popular button p,.st-key-popular button div{font-size:.82rem!important;line-height:1.5!important}
.pop-label{font-size:.8rem;font-weight:700;color:#c4544a;line-height:1.2;padding:0 0 .15rem;display:block;letter-spacing:.06em;text-transform:uppercase}
.st-key-popular [data-testid="stMarkdownContainer"]{overflow:visible;margin-bottom:0}
.st-key-popular [data-testid="stElementContainer"]{height:auto!important}
.st-key-qbox div:has(> input),.st-key-qbox [data-baseweb="input"]{border:2px solid #c8a96e!important;border-radius:10px!important;background:#1d1a14!important;box-shadow:0 0 0 3px rgba(200,169,110,.12)}
.st-key-qbox div:has(> input):focus-within,.st-key-qbox [data-baseweb="input"]:focus-within{box-shadow:0 0 0 4px rgba(200,169,110,.35)}
.st-key-qbox [data-baseweb="base-input"]{background:transparent!important}
.st-key-qbox input{font-size:1.1rem!important;height:3.2rem;padding-left:2.7rem!important;color:#f1e6cc!important;background-color:transparent!important;
 background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='22' height='22' viewBox='0 0 24 24' fill='none' stroke='%23c8a96e' stroke-width='2.5' stroke-linecap='round'%3E%3Ccircle cx='10.5' cy='10.5' r='6.5'/%3E%3Cpath d='M15.5 15.5 21 21'/%3E%3C/svg%3E") no-repeat .8rem center!important}
.st-key-qbox input::placeholder{color:#b9ab8c!important;opacity:1}
.qtip{font-size:.82rem;color:#b9ab8c;margin:-.35rem 0 .1rem .2rem}
.st-key-dossier{border-color:#c8a96e!important;background:linear-gradient(180deg,#1d1a13,#141310)}
.dos-kicker{font:700 .72rem 'Courier New',monospace;letter-spacing:.16em;color:#c4544a}
.dos-title{font-family:Georgia,'Times New Roman',serif;font-size:1.25rem;line-height:1.3;color:#ecd9b0;margin:.1rem 0 .25rem}
.dos-noimg{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:.25rem;height:180px;
 background:#1c1810;border:1px dashed #5a4a2e;border-radius:4px;text-decoration:none!important;color:#c8a96e!important;font-size:1.6rem}
.dos-noimg b{font-size:.85rem}.dos-noimg span{font-size:.75rem;opacity:.7}
.dos-img{width:100%;max-height:300px;object-fit:contain;background:#f1ece0;border-radius:4px;border:1px solid #3a3528}
.dos-ex{font-family:Georgia,serif;font-size:.86rem;line-height:1.45;opacity:.85;margin:.45rem 0}
.dos-ex span{font-family:inherit;font-style:italic;opacity:.6;font-size:.76rem}
.trail-head{font:700 .66rem 'Courier New',monospace;letter-spacing:.14em;color:#b98a4e;margin:.3rem 0 0}
[class*="-trail"] button p{font-size:.8rem;color:#c8a96e}
.st-key-dos-terms button{border-color:#6b5a38;background:#1f1b13}
.st-key-dos-terms button p{font-weight:600;color:#ecd9b0}
.st-key-scroller{height:0;overflow:hidden;margin:0!important}
[class*="st-key-dos-near"] button,[class*="st-key-dos-near"] button *{justify-content:flex-start!important;text-align:left!important}
[class*="st-key-dos-near"] button p{font-size:.88rem}
.st-key-dos-top{justify-content:space-between}
.st-key-favstore{display:none}
.st-key-favbox{border-color:#c8a96e!important;background:#15130f}
.fav-head{font-family:'Courier New',monospace;font-size:.8rem;letter-spacing:.14em;color:#c8a96e;font-weight:700}
.fav-t{font-size:.92rem;line-height:1.3}.fav-t a{color:#ecd9b0;text-decoration:none}
.fav-t span{display:block;font-size:.72rem;opacity:.6}
[class*="st-key-fav-row-"]{flex-wrap:nowrap!important;border-top:1px solid #2a251c;padding-top:.3rem}
[class*="st-key-fav-row-"] > div:first-child{flex:1 1 auto;min-width:0}
.st-key-dos-top button p{color:#c8a96e}
[class*="-explainer"]{border-color:#5a6b7d!important;background:#15191e}
.exp-head{font:700 .74rem 'Courier New',monospace;letter-spacing:.14em;color:#9fb3c8;margin-bottom:.35rem}
.exp-text{font-family:Georgia,'Times New Roman',serif;font-size:.95rem;line-height:1.55;color:#e3e8ee}
.exp-src{font-size:.76rem;opacity:.7;margin:.35rem 0 .2rem}
.exp-src a{color:#9fb3c8!important}
.exp-sub{font:700 .64rem 'Courier New',monospace;letter-spacing:.12em;color:#9fb3c8;margin:.6rem 0 .2rem}
.exp-links{display:flex;flex-direction:column;gap:.3rem}
.exp-link{font-size:.86rem;color:#dfe6ee!important;text-decoration:none;border-left:2px solid #5a6b7d;padding-left:.5rem}
/* ── "Thinking" signals: spy-style instead of Streamlit's runner and gray circle ── */
/* ── Always-on status light, top-left: STANDING BY when idle, DECRYPTING + sweeping radar while loading ── */
[data-testid="stStatusWidgetRunningIcon"]{display:none!important}
.stApp::before{content:"STANDING BY";position:fixed;top:16px;left:16px;z-index:1000001;pointer-events:none;
 font:700 .66rem 'Courier New',monospace;letter-spacing:.16em;color:rgba(200,169,110,.45);padding-left:24px;line-height:16px}
.stApp::after{content:"";position:fixed;top:16px;left:16px;width:16px;height:16px;border-radius:50%;z-index:1000002;
 pointer-events:none;box-sizing:border-box;border:1px solid rgba(90,220,130,.3);
 background:radial-gradient(circle,rgba(90,220,130,.45) 0 1.5px,transparent 2px)}
.stApp[data-test-script-state="running"]::before,.stApp:has([data-testid="stStatusWidget"])::before{
 content:"DECRYPTING";color:#e0574c;animation:ah-blink 1.1s steps(2,start) infinite}
.stApp[data-test-script-state="running"]::after,.stApp:has([data-testid="stStatusWidget"])::after{
 border-color:rgba(90,220,130,.65);
 background:conic-gradient(from 0deg,rgba(90,220,130,0) 0deg,rgba(90,220,130,.8) 70deg,rgba(90,220,130,0) 71deg),
            radial-gradient(circle,rgba(90,220,130,.95) 0 1.5px,transparent 2px);
 animation:ah-sweep 1.4s linear infinite}
[data-testid="stSpinnerIcon"]{border:1px solid rgba(90,220,130,.55)!important;border-radius:50%!important;
 width:1.35rem!important;height:1.35rem!important;
 background:conic-gradient(from 0deg,rgba(90,220,130,0) 0deg,rgba(90,220,130,.7) 70deg,rgba(90,220,130,0) 71deg),
            linear-gradient(rgba(90,220,130,.25),rgba(90,220,130,.25)) center/100% 1px no-repeat,
            linear-gradient(rgba(90,220,130,.25),rgba(90,220,130,.25)) center/1px 100% no-repeat,
            radial-gradient(circle,rgba(90,220,130,.08) 0 60%,transparent 61%)!important;
 animation:ah-sweep 1.4s linear infinite!important}
@keyframes ah-sweep{to{transform:rotate(360deg)}}
@keyframes ah-blink{0%{opacity:1}50%{opacity:.25}100%{opacity:1}}

.dos-part{font-size:.82rem;color:#c8a96e;margin:.5rem 0 .3rem}
.st-key-dos-pn button{min-width:9rem}
.ww-head{font:700 .66rem 'Courier New',monospace;letter-spacing:.14em;color:#b98a4e;margin:.6rem 0 .1rem}
.redact{margin:.5rem 0}
.redact-label{font:700 .7rem 'Courier New',monospace;letter-spacing:.12em;color:#e6dccb}
.redact-bar{height:10px;background:#2a2620;border:1px solid #4a4030;border-radius:2px;margin:.3rem 0;overflow:hidden}
.redact-bar span{display:block;height:100%;background:repeating-linear-gradient(90deg,#000 0 14px,#111 14px 16px)}
.redact-note{font-size:.72rem;opacity:.6}
.st-key-otd-box{border-color:#5a4a2e!important;background:#15130f}
.otd-h{font:700 .66rem 'Courier New',monospace;letter-spacing:.13em;color:#c4544a;margin-bottom:.35rem}
.otd-t{font-family:Georgia,serif;font-size:1.02rem;color:#ecd9b0;line-height:1.3}
.otd-x{font-size:.86rem;margin:.3rem 0;color:#e6dccb}
.otd-src{font-size:.72rem;opacity:.6;margin:.3rem 0 .4rem}
.otd-src a{color:inherit!important}
.otd-list{display:flex;flex-direction:column;gap:.35rem}
.otd-n{font-family:Georgia,serif;font-size:.88rem;line-height:1.4;color:#e3e3e3!important;text-decoration:none}
.st-key-mystery{border-color:#7a3a33!important;background:#191210}
[class*="-tile-mys"] button{background:linear-gradient(160deg,#25140f,#140c0a);border-color:#6b3a30}
.redbar{background:#000;border-radius:2px;padding:0 .2rem;box-shadow:0 0 0 1px #333}
.myst-jargon{font-size:.8rem;color:#b9ab8c;margin:.25rem 0}
.st-key-mystery [data-testid="stRadio"] label p{font-size:.92rem}
.exp-link-line{font-size:.92rem;color:#e3e8ee;margin:.1rem 0 .45rem}
.otd-row{border-top:1px solid #3a3226;padding:.55rem 0 .4rem}
.otd-topic{font:700 .78rem 'Courier New',monospace;letter-spacing:.12em;color:#e8d3a0;text-transform:uppercase;margin-bottom:.3rem}
.otd-pair{display:grid;grid-template-columns:1fr 1fr;gap:.8rem;font-family:Georgia,serif;font-size:.88rem;line-height:1.4;color:#e6dccb}
.otd-pair .otd-h{display:block;font:700 .62rem 'Courier New',monospace;letter-spacing:.12em;color:#c4544a;margin-bottom:.15rem}
.otd-pair a{color:#e6dccb!important}
.otd-dim{opacity:.6;font-size:.78rem}
.otd-quiet{opacity:.75;font-style:italic}
@media (max-width:640px){.otd-pair{grid-template-columns:1fr;gap:.45rem}}

.st-key-otd-places button{border-color:#5a4a2e;background:#1c1810}
.st-key-otd-places button p{font-weight:600;color:#ecd9b0}
.ba-head{font:700 .9rem 'Courier New',monospace;letter-spacing:.18em;color:#e8e2d4;margin-top:.4rem}
.ba-tag{font:700 .68rem 'Courier New',monospace;letter-spacing:.14em;padding:.3rem .55rem;border-radius:3px;display:inline-block;margin:.4rem 0}
.ba-tag.shut{background:#000;color:#c4544a;border:1px solid #4a1f1b}
.ba-tag.open{background:#13261a;color:#7fd99a;border:1px solid #2c5a3a}
.ba-sub{font:700 .64rem 'Courier New',monospace;letter-spacing:.14em;color:#b98a4e;margin:.7rem 0 .15rem}
.ba-text{font-size:.9rem;line-height:1.45;opacity:.9}
.nara-photo{display:block;text-decoration:none!important;border:1px solid #3d5a80;border-bottom:none;border-radius:8px 8px 0 0;overflow:hidden;background:#0b0f15}
.nara-photo img{display:block;width:100%;height:104px;object-fit:cover;filter:sepia(.25) contrast(1.05)}
.nara-photo span{display:block;font-size:.68rem;line-height:1.25;color:#9fb3cc;padding:.25rem .4rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
[class*="st-key-nara-cell-"]{gap:0!important}
[class*="st-key-nara-cell-"] [data-testid="stMarkdownContainer"]{margin-bottom:0!important}
[class*="st-key-nara-cell-"] [data-testid="stElementContainer"]{margin:0!important}
[class*="st-key-nara-cell-"] .stMarkdown{margin-bottom:-1rem}
[class*="st-key-nara-cell-"]:has(.nara-photo) button{border-top-left-radius:0!important;border-top-right-radius:0!important}
.st-key-nara-box{border-color:#3d5a80!important;background:linear-gradient(180deg,#121a26,#0f1218)}
.st-key-nixon-box{border-color:#7a5a3a!important;background:linear-gradient(180deg,#1a140e,#120f0b)}
.nixon-cue{font-size:.85rem;color:#d9a066;margin:.15rem 0 .3rem}.nixon-cue span{opacity:.6;font-size:.72rem}
.subs{max-height:340px;overflow-y:auto;border-left:3px solid #7a5a3a;padding-left:.5rem}
.sub-line{display:flex;gap:.55rem;align-items:baseline}.sub-line span{font:600 .72rem 'Courier New',monospace;color:#d9a066;min-width:2.6rem}
.sub-line p{margin:.1rem 0;font-size:.9rem;line-height:1.35}.sub-line p.sub-low{opacity:.45}
.nixon-pub{font-size:.78rem;color:#c8b48a;margin:.1rem 0 .35rem;opacity:.85}
.hjc-p span{display:block;font:600 .7rem 'Courier New',monospace;color:#d9a066;margin-top:.45rem}.hjc-p span a{color:#d9a066}
.hjc-p p{margin:.15rem 0;font-size:.9rem;line-height:1.4}
.st-key-nixon-famous button{min-height:0!important;padding:.1rem .6rem!important;border-color:#7a5a3a!important}
.st-key-nixon-famous button p{font-size:.82rem!important}
.ufo-kicker{font:700 .72rem 'Courier New',monospace;letter-spacing:.18em;color:#7fd6a4}
.st-key-ufo-box{border-color:#2f6b4f!important;background:linear-gradient(180deg,#0e1a14,#0c110f)}
[class*="st-key-ufo-rail"]{overflow-x:auto;flex-wrap:nowrap!important;padding-bottom:.4rem;scroll-snap-type:x mandatory}
[class*="st-key-ufo-rail"] > [data-testid="stLayoutWrapper"]{flex:0 0 210px!important;min-width:210px!important;max-width:210px!important;scroll-snap-align:start}
[class*="st-key-ufo-mini-"]{background:#0f1612;border-color:#24453a!important;padding:.5rem!important;width:100%}
.ufo-th{width:100%;height:118px;object-fit:cover;border-radius:4px;background:#0a0f0c;display:block}
.ufo-noth{display:flex;align-items:center;justify-content:center;font-size:2.2rem}
.ufo-when{font:700 .68rem 'Courier New',monospace;color:#7fd6a4;letter-spacing:.08em;margin-top:.35rem}
.ufo-hook{font-size:.84rem;line-height:1.3;color:#d6e6dc;min-height:4.4em}
.ufo-title{font-family:Georgia,serif;font-size:1.1rem;color:#e6f2ea;margin:.2rem 0}
.prov{display:inline-block;font:600 .74rem system-ui,sans-serif;color:#e8d9b5;background:rgba(200,169,110,.12);
      border:1px solid rgba(200,169,110,.35);border-radius:3px;padding:2px 7px;margin:.3rem 0 .2rem}
.img-wrap{position:relative;display:block}
.img-tag{position:absolute;top:6px;left:6px;z-index:2;font:700 .7rem system-ui,sans-serif;color:#111;background:#f0c869;
         border-radius:3px;padding:2px 6px;box-shadow:0 1px 4px rgba(0,0,0,.5)}
/* ── Breaking tab ── */
@keyframes brkpulse{0%{box-shadow:0 0 0 0 rgba(255,59,48,.7)}70%{box-shadow:0 0 0 10px rgba(255,59,48,0)}100%{box-shadow:0 0 0 0 rgba(255,59,48,0)}}
.brk-hero{position:relative;overflow:hidden;border-radius:10px;padding:1.2rem 1.1rem 1rem;margin:.2rem 0 1rem;
          background:radial-gradient(120% 140% at 0% 0%,#5c0f0b 0%,#2a0806 45%,#0e0b09 100%);border:1px solid #7a1c15}
.brk-hero::after{content:"TOP SECRET";position:absolute;right:-30px;top:18px;transform:rotate(18deg);font:900 2.6rem 'Courier New',monospace;
                 color:rgba(255,80,60,.08);letter-spacing:.1em;pointer-events:none}
.brk-live{display:flex;align-items:center;gap:.5rem;font:800 .74rem 'Courier New',monospace;letter-spacing:.2em;color:#ff6b5e}
.brk-live .dot{width:10px;height:10px;border-radius:50%;background:#ff3b30;animation:brkpulse 1.6s infinite}
.brk-h1{font-family:Georgia,serif;font-size:1.75rem;line-height:1.15;color:#fff;margin:.45rem 0 .5rem;text-shadow:0 2px 12px #000}
.brk-deck{font-size:.98rem;line-height:1.5;color:#f0dcc4;max-width:46rem}
.brk-stats{display:flex;flex-wrap:wrap;gap:.5rem;margin-top:.9rem}
.brk-stats div{background:rgba(0,0,0,.35);border:1px solid rgba(255,107,94,.35);border-radius:6px;padding:.35rem .7rem;min-width:5.5rem}
.brk-stats b{display:block;font:800 1.25rem Georgia,serif;color:#ffcf99}
.brk-stats span{font:.68rem 'Courier New',monospace;letter-spacing:.08em;text-transform:uppercase;color:#e3c8a8}
.brk-sec{font:800 .8rem 'Courier New',monospace;letter-spacing:.2em;color:#ff6b5e;margin:1.3rem 0 .5rem;
         border-bottom:1px solid rgba(255,107,94,.3);padding-bottom:.3rem}
.brk-num{font:900 2.4rem Georgia,serif;color:rgba(255,107,94,.55);line-height:1;margin:.9rem 0 -.2rem}
.brk-item{display:flex;gap:.8rem;align-items:flex-start;margin:.3rem 0 .35rem}
.brk-thumb{position:relative;flex:none;display:block}
.brk-thumb img{width:84px;height:108px;object-fit:cover;object-position:top;border-radius:4px;border:1px solid #3a3426;
               filter:sepia(.25) contrast(1.05);background:#f2ead8}
.brk-item.big .brk-thumb img{width:110px;height:142px}
.brk-new{position:absolute;top:6px;left:-4px;background:#ff3b30;color:#fff;font:800 .6rem 'Courier New',monospace;
         letter-spacing:.1em;padding:1px 5px;border-radius:2px;box-shadow:0 1px 4px rgba(0,0,0,.6)}
.brk-when{font:700 .68rem 'Courier New',monospace;letter-spacing:.08em;text-transform:uppercase;color:#c8a96e}
.brk-hook{font-family:Georgia,serif;font-size:1.08rem;line-height:1.25;color:#f6ead2;margin:.15rem 0 .3rem}
.brk-item.big .brk-hook{font-size:1.3rem}
.brk-sum{font-size:.88rem;line-height:1.45;color:#d9cdb4;display:-webkit-box;-webkit-line-clamp:4;-webkit-box-orient:vertical;overflow:hidden}
.brk-code{font-size:.68rem;opacity:.45;margin-top:.25rem}
.brk-full{font-size:.92rem;line-height:1.5;color:#efe3c9;border-left:3px solid #ff6b5e;padding:.2rem 0 .2rem .7rem;margin:.3rem 0 .6rem}
.brk-banner{display:flex;align-items:center;gap:.55rem;background:linear-gradient(90deg,#5c0f0b,#1a0907);border:1px solid #7a1c15;
            border-radius:8px;padding:.55rem .8rem;margin:.1rem 0 .3rem;color:#fff;font-size:.92rem}
.brk-banner b{font:800 .7rem 'Courier New',monospace;letter-spacing:.18em;color:#ff6b5e;white-space:nowrap}
.brk-banner .dot{width:9px;height:9px;flex:none;border-radius:50%;background:#ff3b30;animation:brkpulse 1.6s infinite}
.nw-box{border:1px solid #3a3426;border-left:3px solid #c4544a;border-radius:8px;padding:.6rem .8rem .5rem;margin:.6rem 0 .4rem;background:#12110e}
.nw-k{font:800 .7rem 'Courier New',monospace;letter-spacing:.18em;color:#e0675c;margin-bottom:.2rem}
.nw-row{display:block;text-decoration:none!important;padding:.42rem 0;border-bottom:1px solid rgba(200,169,110,.15)}
.nw-row:last-of-type{border-bottom:none}
.nw-t{display:block;color:#f1e4c8!important;font-family:Georgia,serif;font-size:.98rem;line-height:1.3}
.nw-row:hover .nw-t{text-decoration:underline}
.nw-m{display:block;font:.68rem 'Courier New',monospace;letter-spacing:.06em;color:#c8a96e;margin-top:.15rem}
.nw-foot{font-size:.68rem;opacity:.5;margin-top:.25rem}
.ex-row{display:flex;gap:.7rem;align-items:flex-start;margin-top:.4rem}
.ex-hero{position:relative;height:330px;margin:-.2rem -.2rem .5rem;border-radius:8px;overflow:hidden;background:#000 center/cover no-repeat}
.ex-hero::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.05) 25%,rgba(0,0,0,.6) 55%,rgba(0,0,0,.95))}
.ex-over{position:absolute;left:0;right:0;bottom:0;z-index:2;padding:.9rem 1rem}
.ex-over .ex-h{font-size:1.6rem;line-height:1.15;color:#fff;text-shadow:0 2px 8px #000}
.ex-over .ex-src{color:#e8d9b5;opacity:.9}
.ex-stamp{position:absolute;top:14px;right:12px;z-index:2;transform:rotate(7deg);font:900 .95rem 'Courier New',monospace;
          letter-spacing:.14em;color:#e0453a;border:3px solid #e0453a;padding:2px 10px;background:rgba(0,0,0,.35)}
.ex-tag{top:12px;left:12px}
.ex-official{font-size:.72rem;opacity:.55;margin-top:.15rem}
.ufo-big{width:100%;max-height:340px;object-fit:contain;background:#000;border-radius:4px;margin:.3rem 0}
.ufo-report{max-height:380px;overflow-y:auto;font:14px/1.45 Georgia,serif;color:#e8efe9;background:#0a0f0c;border-left:3px solid #2f6b4f;padding:.5rem .7rem;white-space:normal}
[class*="st-key-ufo-rel-"]{flex-wrap:nowrap!important;border-top:1px solid #1c3329;padding-top:.3rem}
[class*="st-key-ufo-rel-"] > div:nth-child(1){flex:1 1 auto;min-width:0}
.ufo-desc{font-size:.92rem;line-height:1.45;color:#d6e6dc;margin:.4rem 0}
[class*="st-key-ufo-dig-"] button{min-height:0!important;padding:.15rem .6rem!important;border-color:#2f6b4f!important}
.st-key-ufo-acc-head{justify-content:space-between}
.st-key-ufo-pics-head{justify-content:space-between}
.st-key-ufo-top{justify-content:space-between}
.ufo-rth{width:56px;height:44px;object-fit:cover;border-radius:3px;flex:0 0 56px}
[class*="st-key-ufo-row-"]{flex-wrap:nowrap!important;border-top:1px solid #1c3329;padding-top:.3rem}
[class*="st-key-ufo-row-"] > div:nth-child(1){flex:1 1 auto;min-width:0}
.st-key-exhibit{border-color:#c8a96e!important;background:radial-gradient(120% 80% at 50% 0%,#2a2214 0%,#15120c 70%);padding:.8rem!important}
.ex-k{font:700 .72rem 'Courier New',monospace;letter-spacing:.2em;color:#c8a96e}
.ex-img{width:100%;max-height:230px;object-fit:cover;border-radius:6px;margin:.45rem 0;background:#000}
.ex-kick{font:700 .7rem 'Courier New',monospace;letter-spacing:.14em;color:#7fd6a4;margin-top:.25rem}
.ex-h{font-family:Georgia,serif;font-size:1.18rem;line-height:1.25;color:#f3e6c8;margin:.1rem 0}
.ex-src{font-size:.78rem;opacity:.65}
.ex-b{font-size:.9rem;line-height:1.4;color:#e1d6bd;margin:.35rem 0 .2rem}
.nixon-kicker{font:700 .72rem 'Courier New',monospace;letter-spacing:.18em;color:#d9a066}
.st-key-nixon-try button{min-height:0!important;padding:.1rem .7rem!important}
.nara-kicker{font:700 .72rem 'Courier New',monospace;letter-spacing:.18em;color:#8fb3de}
.nara-title{font-family:Georgia,serif;font-size:1.25rem;color:#e6eef8;margin:.15rem 0 .2rem}
[class*="nara-tile-"] button{height:auto!important;min-height:132px;align-items:flex-start;justify-content:flex-start;text-align:left;padding:.7rem .75rem;
 background:linear-gradient(160deg,#17202d,#10151d);border:1px solid #2e4260;border-radius:8px}
[class*="nara-tile-"] button *{white-space:normal!important;overflow:visible!important;text-overflow:clip!important}
[class*="nara-tile-"] button p{font-size:.74rem;line-height:1.3;opacity:.85;margin:0;text-align:left}
[class*="nara-tile-"] button p strong{display:block;font-size:.9rem;color:#cfe0f5;opacity:1;margin:.3rem 0 .25rem}
.which{font-size:.82rem;line-height:1.35;opacity:.7;margin:.4rem 0 .2rem}
.links{display:flex;flex-wrap:wrap;gap:.45rem;margin:.35rem 0 .1rem}
.links a{font-size:.82rem;font-weight:600;text-decoration:none;color:#c8a96e;border:1px solid #3a3528;border-radius:999px;padding:.22rem .7rem;background:#171714}
.links a:hover{border-color:#c8a96e}
.intro{font-size:.88rem;opacity:.75;margin:.2rem 0 .6rem}
[class*="-tile"] button{height:118px;align-items:flex-start;justify-content:flex-start;text-align:left;
  padding:.7rem .75rem;background:linear-gradient(160deg,#1f1c15,#14130f);border:1px solid #3a3528;border-radius:8px}
[class*="-tile"] button:hover{border-color:#c8a96e;background:linear-gradient(160deg,#29241a,#16140f)}
[class*="-tile"] button *{white-space:normal!important;overflow:visible!important;text-overflow:clip!important}
[class*="-tile"] button p{font-size:.76rem;line-height:1.3;opacity:.82;margin:0;text-align:left}
[class*="-tile"] button p strong{display:block;font-size:.92rem;line-height:1.2;color:#e8d3a0;opacity:1;margin:.3rem 0 .25rem}
[class*="-tilesel-"] button{border-color:#c8a96e;box-shadow:0 0 0 1px #c8a96e inset;background:linear-gradient(160deg,#3a3020,#1c1810)}
[class*="-tile-anc"] button{background:linear-gradient(160deg,#2a2013,#17120b);border-color:#6b5230}
.corp-card{background:#17181b;border:1px solid #34373d;border-left:3px solid #8a9bb0;border-radius:6px;padding:.85rem 1rem;margin:.6rem 0 .1rem}
.corp-title{font-weight:700;font-size:1.05rem;color:#dfe6ee;margin-bottom:.25rem}
.corp-what{font-size:.88rem;opacity:.85;margin-bottom:.35rem}
.corp-src{font-size:.8rem;font-weight:600;color:#9fb3c8!important;text-decoration:none}
[class*="st-key-corpgo"] button p{color:#c8a96e;font-weight:600;font-size:.85rem}
[class*="-tile-corp"] button{background:linear-gradient(160deg,#1a1d22,#121417);border-color:#3c4450}
.topic-head{font:700 1.35rem 'Courier New',monospace;color:#c8a96e;margin:1rem 0 .1rem}
.sect{font:700 .7rem 'Courier New',monospace;letter-spacing:.16em;color:#c8a96e;margin:1rem 0 .3rem}
.anc-intro{font-family:Georgia,'Times New Roman',serif;font-size:1rem;line-height:1.55;color:#e6d6b8;
           border-left:3px solid #b98a4e;padding:.2rem .9rem;margin:.3rem 0 1rem}
.anc-card{background:#1c1710;border:1px solid #4a3a22;border-radius:6px;padding:1rem 1.1rem;margin:0 0 .9rem}
.anc-img{width:100%;max-height:340px;object-fit:contain;background:#120f0a;border-radius:4px;margin-bottom:.7rem}
.anc-where{font:700 .66rem 'Courier New',monospace;letter-spacing:.12em;text-transform:uppercase;color:#b98a4e}
.anc-title{font-family:Georgia,'Times New Roman',serif;font-size:1.3rem;color:#ecd9b0;margin:.15rem 0 .35rem}
.anc-what{font-size:.9rem;opacity:.85}
.anc-quote{font-family:Georgia,'Times New Roman',serif;font-style:italic;font-size:1rem;line-height:1.55;
           color:#e6d6b8;background:rgba(185,138,78,.08);border-left:3px solid #b98a4e;padding:.5rem .8rem;margin:.6rem 0}
.anc-lang{font-size:.76rem;opacity:.65;font-style:italic;margin:.1rem 0 .45rem}
.anc-src{font-size:.8rem;font-weight:600;color:#b98a4e!important;text-decoration:none}
.met-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px;margin-top:.6rem}
.met-tile{display:flex;flex-direction:column;background:#1c1710;border:1px solid #4a3a22;border-radius:6px;
          overflow:hidden;text-decoration:none!important;color:#e6d6b8!important}
.met-tile img{width:100%;height:140px;object-fit:cover;background:#120f0a}
.met-tile span{font-size:.72rem;padding:.4rem .5rem;line-height:1.3}
</style>
<div class="eyebrow">Exhibit A · Declassified</div>
<a class="brand-link" href="./" target="_self"><div class="brand">Archive Hunter</div></a>
<div class="tagline">Once-secret files from the CIA, FBI, NSA, Pentagon and more, searchable in one place.</div>
""", unsafe_allow_html=True)

SCREEN_JS = """
export default function(component) {
  const { setStateValue } = component;
  const send = () => {
    const w = window.innerWidth, wide = w >= %d ? 1 : 0;
    if (window.__ahWide !== wide) { window.__ahWide = wide; setStateValue("w", w); }
  };
  send();
  if (!window.__ahResize) {
    window.__ahResize = 1;
    window.addEventListener("resize", () => { clearTimeout(window.__ahT); window.__ahT = setTimeout(send, 400); });
  }
}
""" % WIDE_AT


@st.cache_resource
def _screen_component():
    return st.components.v2.component("ah_screen", js=SCREEN_JS)


def screen_sync():
    """Learn the screen width once (and again if the window is resized across the line) and switch layouts."""
    try:
        res = _screen_component()(key="screen", default={"w": None}, on_w_change=lambda: None)
        w = res.get("w") if isinstance(res, dict) else getattr(res, "w", None)
    except Exception:
        return
    if w and w != st.session_state.get("screen_w"):
        st.session_state["screen_w"] = w
        if st.session_state.get("view_pref") is None and (w >= WIDE_AT) != WIDE:
            st.rerun()


screen_sync()
if WIDE:
    st.markdown("""<style>
[data-testid="stMainBlockContainer"],.block-container{max-width:1400px!important;padding-left:2.5rem!important;padding-right:2.5rem!important}
.brand{font-size:3.3rem}
.tagline{font-size:1.15rem;max-width:60rem}
.ex-hero{height:440px}
.ex-over .ex-h{font-size:2.3rem}
.st-key-popular [data-testid="stButtonGroup"]>div{flex-wrap:wrap!important;overflow-x:visible}
.st-key-searchwrap{max-width:860px;margin:0 auto}
.st-key-reader{position:sticky;top:3.5rem;max-height:calc(100vh - 4.5rem);overflow-y:auto;
               border:1px solid #3a3426;border-radius:8px;padding:.9rem 1rem;background:#12110e}
.reader-k{font:700 .72rem 'Courier New',monospace;letter-spacing:.18em;color:#c8a96e}
.reader-t{font-family:Georgia,serif;font-size:1.35rem;color:#f3e6c8;margin:.2rem 0 .5rem}
.st-key-results-grid .passage{font-size:.9rem}
</style>""", unsafe_allow_html=True)
st.markdown('<style>.st-key-screen{display:none}</style>', unsafe_allow_html=True)

ALL = list(SOURCES)
ss = st.session_state
ss.setdefault("results", [])
ss.setdefault("status", {})
ss.setdefault("open_doc", None)
ss.setdefault("ocr_doc", None)
ss.setdefault("query", "")


@st.cache_data(ttl=1800, show_spinner=False)    # new random batch every 30 minutes
def cached_pool(v=APP_CODE_VERSION):    # version in the key: an update throws out old answers
    """Top Secret documents: the pool gathered daily by GitHub Actions (instant), else a live search (~30 s)."""
    import json
    from datetime import date
    try:
        try:      # the server stays up for weeks between updates: prefer the copy GitHub refreshed today
            saved = sources.requests.get("https://raw.githubusercontent.com/michaelgcorn-sys/Archivehunter/main/data/"
                                         "top_secret_pool.json", timeout=10).json()
        except Exception:
            with open(os.path.join(os.path.dirname(__file__), "data", "top_secret_pool.json")) as f:
                saved = json.load(f)
        age = (date.today() - date.fromisoformat(saved["made"])).days
        if saved.get("docs") and age <= 7:
            return saved["docs"]
    except Exception:
        pass
    return top_secret_pool()


def _tile_href(r):
    ident = ident_from_url(r["url"])
    return f"?doc={ident}" if ident else r["url"]      # CIA files open as a dossier inside the app


def _tile_target(r):
    return "_self" if ident_from_url(r["url"]) else "_blank"


@st.fragment
def top_secret_strip():
    pool = cached_pool(APP_CODE_VERSION)
    if not pool:
        return
    hot = [r for r in pool if r.get("interest", 0) > 0]
    rest = [r for r in pool if r.get("interest", 0) <= 0]
    rnd = random.Random(ss.setdefault("ts_seed", random.randrange(10 ** 6)))   # stays put until the reader asks
    picks = rnd.sample(hot, min(8, len(hot)))                        # mostly exciting ones
    picks += rnd.sample(rest, min(10 - len(picks), len(rest)))
    rnd.shuffle(picks)
    cards = []
    for r in picks:
        if r.get("thumb"):
            img = f'<div class="ts-img" style="background-image:url(\'{html.escape(r["thumb"])}\')">'
        else:
            img = f'<div class="ts-img folder">{html.escape(r["source"].upper())}'
        year = f" · {r['date']}" if r["date"] else ""
        cards.append(
            f'<a class="ts-card" href="{html.escape(_tile_href(r))}" target="{_tile_target(r)}">{img}'
            f'<span class="ts-stamp">TOP SECRET</span></div><div class="ts-body">'
            f'<span class="ts-src">{html.escape(r["source"])}{year}</span>'
            f'<span class="ts-title">{html.escape(r["title"])}</span></div></a>')
    st.markdown(
        '<div class="ts-intro"><div class="ts-kicker">● TOP SECRET · SPIES, COUPS & COVERT OPERATIONS</div>'
        '<div class="ts-title-big">The files they stamped Top Secret</div>'
        '<div class="ts-blurb">The highest classification the U.S. government uses: spy reports, assassination plots, '
        'nuclear plans and covert operations, from the CIA, the National Security Archive and the Energy Department. '
        'Every one of these was once locked away and has since been declassified. Swipe, then tap one to read it.</div>'
        '</div>', unsafe_allow_html=True)
    if st.button("🔄 Show another batch", key="ts-reroll", type="tertiary",
                 help="Swap in a different set of documents marked Top Secret"):
        ss.ts_seed = random.randrange(10 ** 6)
        st.rerun(scope="fragment")
    st.markdown(
        f'<div class="ts-head"><b>{len(pool)} DOCUMENTS</b><span>a new mix every day · swipe →</span></div>'
        f'<div class="ts-strip">{"".join(cards)}</div>', unsafe_allow_html=True)


@st.cache_data(ttl=3600, show_spinner=False)
def cached_search(q, names, v=APP_CODE_VERSION):
    return search_all(q, list(names))


@st.cache_data(ttl=6 * 3600, show_spinner=False, max_entries=60)
def cached_passages(url, q, ocr=False, v=APP_CODE_VERSION):
    return find_passages(url, q, ocr=ocr)



# ════════════════════════════════════════════════════════════════════════════
# Dossier: one CIA document opened inside the app, with a trail to follow
# ════════════════════════════════════════════════════════════════════════════
ss.setdefault("trail", [])

# ── Saved files (⭐): kept in this browser's own storage, so they survive refreshes and app updates ──
FAV_KEY = "archivehunter_saved_v1"
FAV_JS = """
export default function(component) {
  const { data, setStateValue } = component;
  const K = "%s";
  let v;
  try {
    if (data && typeof data.save === "string") { localStorage.setItem(K, data.save); }
    v = localStorage.getItem(K) || "[]";
  } catch (e) { v = "__nostorage__"; }
  if (window.__ahFavSent !== v) { window.__ahFavSent = v; setStateValue("favs", v); }
}
""" % FAV_KEY


@st.cache_resource
def _fav_component():
    return st.components.v2.component("ah_favstore", js=FAV_JS)


ss.setdefault("favs", [])

# ── Share this site: the phone's own share sheet (texts, email, socials), with copy-the-link as backup ──
SHARE_JS = """
export default function(component) {
  const { data, parentElement } = component;
  const btn = parentElement.querySelector("button");
  const note = parentElement.querySelector(".n");
  const url = (data && data.url) || "";
  if (!btn || btn.dataset.ready) return;
  btn.dataset.ready = "1";
  btn.addEventListener("click", async () => {
    const t = "Archive Hunter: once-secret government files, all in one place";
    try { if (navigator.share) { await navigator.share({ title: "Archive Hunter", text: t, url }); return; } }
    catch (e) { if (e && e.name === "AbortError") return; }
    try { await navigator.clipboard.writeText(url); note.textContent = "Link copied. Paste it anywhere."; return; }
    catch (e) {}
    note.innerHTML = 'Copy this link: <span style="user-select:all">' + url + '</span>';
  });
}
"""
SHARE_HTML = '<button class="b">📤 Share this site</button><div class="n"></div>'
SHARE_CSS = """.b{font:600 .9rem system-ui,sans-serif;color:#c8a96e;background:transparent;border:1px solid rgba(200,169,110,.55);
border-radius:999px;padding:.35rem .9rem;cursor:pointer}.b:active{background:rgba(200,169,110,.15)}
.n{font:.8rem system-ui,sans-serif;color:#e6d6b8;margin-top:.3rem;word-break:break-all}"""


@st.cache_resource
def _share_component():
    return st.components.v2.component("ah_share", html=SHARE_HTML, css=SHARE_CSS, js=SHARE_JS)


def share_site_button(key="share-site"):
    url = app_link().rstrip("?") or "https://archivehunter.fly.dev/"
    try:
        _share_component()(key=key, data={"url": url})
    except Exception:
        st.caption(f"Share this link: {url}")



def fav_sync():
    """Load the saved list from this browser once, and write it back whenever it changes."""
    import json
    save = json.dumps(ss.favs) if ss.pop("fav_dirty", False) else None
    try:
        res = _fav_component()(key="favstore", data={"save": save}, default={"favs": None},
                               on_favs_change=lambda: None)
        raw = res.get("favs") if isinstance(res, dict) else getattr(res, "favs", None)
    except Exception:
        ss.fav_storage = False
        return
    if raw == "__nostorage__":
        ss.fav_storage = False
    elif raw is not None:
        ss.fav_storage = True
        if not ss.get("favs_loaded"):
            try:
                got = json.loads(raw)
                ss.favs = [f for f in got if isinstance(f, dict) and f.get("url")] if isinstance(got, list) else []
            except ValueError:
                ss.favs = []
            ss.favs_loaded = True


def is_fav(url):
    return any(f["url"] == url for f in ss.favs)


def toggle_fav(item):
    """item: dict with url, title, source, date (and ident for CIA files)."""
    if is_fav(item["url"]):
        ss.favs = [f for f in ss.favs if f["url"] != item["url"]]
    else:
        keep = {k: str(item.get(k) or "")[:300] for k in ("url", "title", "source", "date", "ident")}
        ss.favs = [keep] + ss.favs[:199]
    ss.fav_dirty = True


def fav_button(item, key, **kw):
    on = is_fav(item["url"])
    st.button("★ Saved" if on else "☆ Save", key=key, on_click=toggle_fav, args=(item,), type="tertiary",
              help="Remove from your saved files" if on else "Keep this in your saved files on this device", **kw)


fav_sync()
KIND_ICON = {"codeword": "🔐", "person": "👤", "place": "🌍", "name": "🏷"}


@st.cache_data(ttl=24 * 3600, show_spinner=False, max_entries=200)
def cached_dossier(ident, v=APP_CODE_VERSION):
    return load_dossier(ident)


@st.cache_data(ttl=7 * 24 * 3600, show_spinner=False, max_entries=300)
def cached_redaction(pdf_url, v=APP_CODE_VERSION):
    return redaction_estimate(pdf_url)


def redaction_meter(d):
    if ss.get("measure") != d["ident"]:
        st.button("⬛ How much was blacked out?", key="dos-redact", on_click=lambda: ss.update(measure=d["ident"]))
        return
    with st.spinner("Measuring the black boxes on each page…"):
        try:
            m = cached_redaction(d["pdf"], APP_CODE_VERSION)
        except Exception:
            st.caption("Couldn't measure this one (the PDF didn't load).")
            return
    pct, pages = m["pct"], m["pages"]
    of = f"first {pages} of {m['total_pages']} pages" if m["total_pages"] > pages else f"all {pages} page{'s' if pages != 1 else ''}"
    if pct == 0:
        msg, fill = "No blacked-out passages found", 0
    elif pct < 1:
        msg, fill = "Under 1% blacked out: a few names or words", 2
    else:
        msg, fill = f"About {pct:.0f}% blacked out", min(100, pct)
    st.markdown(f'<div class="redact"><div class="redact-label">⬛ CENSOR METER · {html.escape(msg)}</div>'
                f'<div class="redact-bar"><span style="width:{fill}%"></span></div>'
                f'<div class="redact-note">Approximate: measured from the scans ({of}). Dark photos or stamps can '
                f'throw it off.</div></div>', unsafe_allow_html=True)


@st.cache_data(ttl=7 * 24 * 3600, show_spinner=False, max_entries=100)
def cached_card(ident, title, year, v=APP_CODE_VERSION):
    return extras.share_card(title, year, "CIA", extras.first_page_image(ident))


@st.cache_data(ttl=24 * 3600, show_spinner=False, max_entries=200)
def cached_folder(ident, v=APP_CODE_VERSION):
    return folder_files(ident)


@st.cache_data(ttl=7 * 24 * 3600, show_spinner=False, max_entries=500)
def cached_translation(text, provider, v=APP_CODE_VERSION):
    return tr.translate(text)


@st.cache_data(ttl=7 * 24 * 3600, show_spinner=False, max_entries=200)
def cached_wiki(article, v=APP_CODE_VERSION):
    return explainers.wiki_summary(article)


@st.cache_data(ttl=24 * 3600, show_spinner=False, max_entries=200)
def cached_briefings(term, v=APP_CODE_VERSION):
    return search_gwu(term, limit=3)


def explainer_card(prog, prefix):
    """Plain-English background on a program, before the raw documents."""
    if not prog:
        return
    try:
        w = cached_wiki(prog["article"], APP_CODE_VERSION)
    except Exception:
        w = None
    try:
        briefs = cached_briefings(prog["term"].title() if len(prog["term"]) > 4 else prog["term"], APP_CODE_VERSION)
    except Exception:
        briefs = []
    if not w and not briefs:
        return
    with st.container(border=True, key=f"{prefix}-explainer"):
        term, name = prog["term"], prog["name"]
        codename = term.replace("-", "").replace(" ", "").upper() not in name.replace("-", "").replace(" ", "").upper()
        if re.search(r"\b19\d\d$", term):      # a place + year deep dive
            st.markdown(f'<div class="exp-head">📖 WHAT WAS HAPPENING · {html.escape(term.upper())}</div>'
                        f'<div class="exp-link-line">In {html.escape(term.rsplit(" ", 1)[1])}, '
                        f'{html.escape(term.rsplit(" ", 1)[0])} meant {html.escape(name)}. Here’s the background:</div>',
                        unsafe_allow_html=True)
        elif codename:      # e.g. AQUATONE -> "the U-2 spy plane program": say how they're connected
            st.markdown(f'<div class="exp-head">📖 WHAT WAS {html.escape(term)}?</div>'
                        f'<div class="exp-link-line"><b>{html.escape(term)}</b> was the code name for '
                        f'{html.escape(name)}. Here’s the background:</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="exp-head">📖 WHAT WAS {html.escape(name.upper())}?</div>', unsafe_allow_html=True)
        if w:
            text = w["extract"]
            if len(text) > 700:
                text = text[:700].rsplit(". ", 1)[0] + "."
            st.markdown(f'<div class="exp-text">{html.escape(text)}</div>'
                        f'<div class="exp-src">Background from Wikipedia · <a href="{html.escape(w["url"])}" '
                        f'target="_blank">Read the full article ↗</a></div>', unsafe_allow_html=True)
        if briefs:
            st.markdown('<div class="exp-sub">EXPERT BRIEFINGS · National Security Archive (historians at GWU)</div>',
                        unsafe_allow_html=True)
            rows = "".join(f'<a class="exp-link" href="{html.escape(b["url"])}" target="_blank">'
                           f'{html.escape(b["title"][:110])} ↗</a>' for b in briefs[:3])
            st.markdown(f'<div class="exp-links">{rows}</div>', unsafe_allow_html=True)


def _scroll(selector=None):
    """Bring the top of the page (or an element) into view after a tap lower down."""
    target = (f"var el=d.querySelector('{selector}'); if(el) el.scrollIntoView({{behavior:'smooth'}});"
              if selector else "var m=d.querySelector('[data-testid=\"stMain\"]'); if(m) m.scrollTo(0,0); window.parent.scrollTo(0,0);")
    code = f"<script>var d=window.parent.document; setTimeout(function(){{{target}}}, 120);/*{random.random()}*/</script>"
    with st.container(key="scroller"):           # our own fixed script, never user input
        if hasattr(st, "iframe"):
            st.iframe(code, height=1)
        else:
            components.html(code, height=0)


def open_dossier(ident):
    st.query_params["doc"] = ident
    ss.scroll_top = True


def close_dossier():
    st.query_params.pop("doc", None)


def follow_term(term):
    """Run a main search for a term from the dossier, and record it on the trail."""
    ss.trail.append({"kind": "search", "q": term, "label": term})
    ss.qbox = term
    ss.run_quick = True
    ss.main_tabs = TAB_SEARCH
    st.query_params.pop("doc", None)
    ss.scroll_results = True


def goto_trail(i):
    step = ss.trail[i]
    ss.trail = ss.trail[:i]          # the step re-adds itself when opened
    if step["kind"] == "doc":
        open_dossier(step["ident"])
    else:
        follow_term(step["q"])


def show_trail(prefix):
    if len(ss.trail) < 2:
        return
    st.markdown('<div class="trail-head">🧵 YOUR TRAIL · tap a step to go back</div>', unsafe_allow_html=True)
    with st.container(horizontal=True, wrap=True, gap="small", key=f"{prefix}-trail"):
        steps = ss.trail[-8:]
        offset = len(ss.trail) - len(steps)
        for j, step in enumerate(steps):
            icon = "📄" if step["kind"] == "doc" else "🔎"
            last = j == len(steps) - 1
            st.button(f"{icon} {step['label'][:32]}{' ←' if last else ''}", key=f"{prefix}-step-{offset + j}",
                      on_click=goto_trail, args=(offset + j,), disabled=last, type="tertiary")


def app_link(**params):
    """A link that opens the app on a specific find, e.g. app_link(ufo=157) or app_link(tape="886-008")."""
    try:
        base = str(st.context.url or "").split("?")[0].replace("/~/+", "").rstrip("/") + "/"
    except Exception:
        base = ""
    if not base.startswith("http"):
        base = ""
    return base + "?" + urllib.parse.urlencode(params)


def share_url(ident):
    try:
        base = str(st.context.url or "").split("?")[0].replace("/~/+", "").rstrip("/") + "/"
    except Exception:
        base = ""
    if not base.startswith("http"):
        base = ""
    return f"{base}?doc={ident}"


@st.cache_data(ttl=7 * 24 * 3600, show_spinner=False, max_entries=500)
def cached_thumb(ident, first, v=APP_CODE_VERSION):
    """A page picture that actually loads: the Archive's thumbnail, else its first page image, else none."""
    import requests as _rq
    for url in (first, f"https://archive.org/download/{ident}/page/n0_w500.jpg"):
        try:
            r = _rq.get(url, timeout=12, headers={"User-Agent": "ArchiveHunter/1.0"}, allow_redirects=True)
            if r.status_code == 200 and r.headers.get("content-type", "").startswith("image") and len(r.content) > 2500:
                return r.url
        except Exception:
            pass
    return None


def render_dossier(ident):
    with st.container(border=True, key="dossier"):
        try:
            with st.spinner("Opening the file…"):
                d = cached_dossier(ident, APP_CODE_VERSION)
        except Exception:
            st.warning("Couldn't open this file just now. Try again in a minute.")
            st.button("✕ Close", key="dos-close-err", on_click=close_dossier)
            return
        if not ss.trail or ss.trail[-1].get("ident") != ident:
            ss.trail.append({"kind": "doc", "ident": ident, "label": d["title"]})
        with st.container(horizontal=True, vertical_alignment="center", key="dos-top"):
            st.markdown(f'<div class="dos-kicker">🕵 DOSSIER · {html.escape(d["doc_id"])}</div>', unsafe_allow_html=True)
            fav_button({"url": d["view"], "title": d["title"], "source": "CIA", "date": (d["date"] or "")[:4],
                        "ident": ident}, key="dos-fav")
            st.button("✕ Close", key="dos-close", on_click=close_dossier, type="tertiary")
        show_trail("dos")
        c1, c2 = st.columns([2, 3])
        thumb = cached_thumb(ident, d["thumb"], APP_CODE_VERSION)
        if thumb:
            c1.markdown(f'<a href="{html.escape(d["view"])}" target="_blank"><img class="dos-img" '
                        f'src="{html.escape(thumb)}" alt="First page"></a>', unsafe_allow_html=True)
        else:
            c1.markdown(f'<a class="dos-noimg" href="{html.escape(d["view"])}" target="_blank">📄<b>Page preview '
                        f'not available</b><span>Tap to read the original</span></a>', unsafe_allow_html=True)
        with c2:
            st.markdown(f'<div class="dos-title">{html.escape(d["title"])}</div>'
                        f'<div class="meta">CIA · {html.escape(d["date"] or "date unknown")}</div>'
                        + (f'<div class="dos-ex"><b>In this brief:</b> {html.escape(" · ".join(d["brief_topics"]))}</div>'
                           if d.get("brief_topics") else
                           f'<div class="dos-ex">“{html.escape(d["excerpt"][:320])}…”'
                           f'<span> · from the first page</span></div>' if d["excerpt"] else
                           '<div class="dos-ex"><span>This is an old scan and its text is too faded for the computer '
                           'to read cleanly, so there\'s no quote here. Tap the page picture to read the original.</span></div>'),
                        unsafe_allow_html=True)
            st.markdown(f'<div class="links"><a href="{html.escape(d["view"])}" target="_blank">📄 Read this document ↗</a> '
                        f'<a href="{html.escape(d["pdf"])}" target="_blank">⬇ PDF</a></div>', unsafe_allow_html=True)

        try:
            folder = cached_folder(ident, APP_CODE_VERSION)
        except Exception:
            folder = []
        ids = [ident_from_url(r["url"]) for r in folder]
        pos = ids.index(ident) if ident in ids else -1
        if pos >= 0 and len(folder) > 1:
            st.markdown(f'<div class="dos-part">📑 Part {pos + 1} of {len(folder)} in this CIA file. Long reports were often '
                        f'scanned as separate documents; page through the rest here.</div>', unsafe_allow_html=True)
            with st.container(horizontal=True, gap="small", key="dos-pn"):
                st.button("◀ Previous part", key="dos-prev", disabled=pos == 0,
                          on_click=open_dossier, args=(ids[pos - 1] if pos > 0 else ident,))
                st.button("Next part ▶", key="dos-next", type="primary", disabled=pos >= len(folder) - 1,
                          on_click=open_dossier, args=(ids[pos + 1] if pos < len(folder) - 1 else ident,))

        redaction_meter(d)
        codewords = " ".join(t for t, k in d["terms"] if k == "codeword")
        explainer_card(explainers.find_program(d["title"]) or explainers.find_program(codewords), "dos")

        sample = (d["text"] or "")[:3000]
        if d.get("readable", True) and tr.looks_foreign(sample):
            label = tr.provider_label()
            if label:
                if st.button(f"🌐 Translate the first page to English ({label})", key="dos-tr", width="stretch"):
                    ss.dos_tr = ident
                if ss.get("dos_tr") == ident:
                    try:
                        text, lang = cached_translation(sample, tr.active_provider(), APP_CODE_VERSION)
                        st.markdown(f'<div class="passage"><div class="pg">MACHINE TRANSLATION'
                                    f'{" FROM " + html.escape(lang.upper()) if lang else ""}</div>{html.escape(text)}</div>',
                                    unsafe_allow_html=True)
                    except Exception as e:
                        st.caption(f"Translation didn't work just now ({type(e).__name__}).")
            else:
                st.caption("🌐 This document isn't in English. In-app translation isn't switched on yet.")

        if d["terms"]:
            st.markdown('<div class="sect">🧵 FOLLOW THE TRAIL</div>'
                        '<div class="intro">Names and codewords from this document. Tap one to search every archive.</div>',
                        unsafe_allow_html=True)
            with st.container(horizontal=True, wrap=True, gap="small", key="dos-terms"):
                for i, (term, kind) in enumerate(d["terms"]):
                    st.button(f"{KIND_ICON[kind]} {term}", key=f"dos-term-{i}", on_click=follow_term, args=(term,))
        else:
            st.caption("No clear names or codewords could be read from this scan. Try the documents filed nearby.")

        others = [(i, r) for i, r in enumerate(folder) if ids[i] != ident]
        if others:
            st.markdown(f'<div class="sect">📑 THE REST OF THIS FILE · {len(folder)} documents</div>', unsafe_allow_html=True)
            for i, r in others[:12]:
                st.button(f"Part {i + 1} · {r['title'][:85]}" + (f"  ·  {r['date'][:4]}" if r["date"] else ""),
                          key=f"dos-near-{i}", on_click=open_dossier, args=(ids[i],), width="stretch",
                          type="tertiary")

        with st.expander("🔗 Share this find"):
            st.code(share_url(ident), language=None, wrap_lines=True)
            st.caption("Copy this link and text or email it. It opens straight to this document in Archive Hunter "
                       "(they need to be invited to the app).")
            if st.button("🖼 Make a DECLASSIFIED image to post", key="dos-card"):
                ss.card_for = ident
            if ss.get("card_for") == ident:
                with st.spinner("Making the image…"):
                    try:
                        png = cached_card(ident, d["title"], (d["date"] or "")[:4], APP_CODE_VERSION)
                        st.image(png, width="stretch")
                        st.download_button("⬇ Save the image", png, file_name=f"declassified-{d['doc_id']}.png",
                                           mime="image/png", key="dos-card-dl", width="stretch")
                    except Exception as e:
                        st.caption(f"Couldn't make the image just now ({type(e).__name__}).")
    if ss.pop("scroll_top", False):
        _scroll()


_ufo_link = st.query_params.get("ufo")
if _ufo_link and str(_ufo_link).isdigit() and ss.get("ufo_link_done") != _ufo_link:
    ss.ufo_open, ss.ufo_link_done, ss.scroll_to = int(_ufo_link), _ufo_link, ".st-key-ufo-box"
_tape_link = st.query_params.get("tape")
if _tape_link and re.fullmatch(r"\d{3}-\d{3}", str(_tape_link)) and ss.get("tape_link_done") != _tape_link:
    ss.nixon_q, ss.tape_link_done, ss.scroll_to = f"conv:{_tape_link}", _tape_link, ".st-key-nixon-box"
_doc = st.query_params.get("doc")
if is_cia_ident(_doc):
    render_dossier(_doc)

@st.cache_data(ttl=24 * 3600, show_spinner=False, max_entries=10)
def cached_mystery(day, v=APP_CODE_VERSION):
    return extras.daily_mystery(day)


def daily_mystery_card():
    from datetime import datetime
    from zoneinfo import ZoneInfo
    today = datetime.now(ZoneInfo("America/New_York")).date()
    week = today.isoformat()            # key for today's guess
    try:
        m = cached_mystery(today, APP_CODE_VERSION)
    except Exception:
        m = None
    if not m:
        return
    with st.container(border=True, key="mystery"):
        bar = '<span class="redbar">' + "&nbsp;" * 14 + "</span>"
        title_html = bar.join(html.escape(p) for p in m["title_parts"])
        st.markdown(f'<div class="exp-head" style="color:#c4544a">🕵 DAILY MYSTERY · {today.strftime("%b %-d").upper()}</div>'
                    f'<div class="intro">A real CIA document from <b>{html.escape(m["year"])}</b>. A program codeword '
                    f'has been blacked out of its title. Use the year and the clues to work out which one.</div>'
                    f'<div class="dos-title">{title_html}</div>'
                    + "".join(f'<div class="myst-jargon"><b>{html.escape(k)}</b> = {html.escape(v)}</div>'
                              for k, v in m.get("jargon", [])),
                    unsafe_allow_html=True)
        labels = {f"{o} · {desc}": o for o, desc in m["options"]}
        guess = st.radio("Which codeword?", list(labels), index=None, key=f"guess2-{week}")
        if guess:
            g = labels[guess]
            what = dict(m["options"])[m["answer"]]
            if g == m["answer"]:
                st.success(f"✅ Correct: {m['answer']}, the CIA's code name for {what}.")
            else:
                st.error(f"❌ Not quite. It was {m['answer']}, the CIA's code name for {what}.")
            ident = ident_from_url(m["url"])
            if ident:
                st.button("🕵 Open the file", key="mystery-open", on_click=open_dossier, args=(ident,))
            explainer_card(explainers.find_program(m["answer"]), "mys")
        st.caption("A new mystery every day.")




@st.cache_data(ttl=6 * 3600, show_spinner=False, max_entries=40)
def cached_cia(q, v=APP_CODE_VERSION):
    return search_cia(q, limit=6)


@st.cache_data(ttl=6 * 3600, show_spinner=False, max_entries=80)
def cached_pdb(day, v=APP_CODE_VERSION):
    return search_pdb(day)


@st.cache_data(ttl=6 * 3600, show_spinner=False, max_entries=10)
def cached_this_day(month, day, v=APP_CODE_VERSION):
    return pdb_on_this_day(month, day)


@st.cache_data(ttl=3600, show_spinner=False, max_entries=40)
def cached_corp(q, v=APP_CODE_VERSION):
    return search_ucsf(q, limit=15)


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def cached_met_image(object_id, v=APP_CODE_VERSION):
    return met_image(object_id)


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def cached_met_gallery(v=APP_CODE_VERSION):
    return met_gallery()


def render_result(r, uid, saved_copy=True, query=None, inline=True):
    """One result card: title, source, buttons, and the "find my words" passages."""
    key = r["url"]
    q_used = query or ss.query
    with st.container(border=True):
        st.markdown(
            f'<div class="src">{html.escape(r["source"])}</div>'
            f'<div class="res-title"><a href="{html.escape(r["url"])}" target="_blank">{html.escape(r["title"])}</a></div>'
            f'<div class="meta">{html.escape(" · ".join(x for x in (r["kind"], r["date"][:4]) if x))}</div>'
            + (f'<div class="snip">{html.escape(r["snippet"])}</div>' if r["snippet"] else ""),
            unsafe_allow_html=True)
        links = [f'<a href="{html.escape(r["url"])}" target="_blank">Open ↗</a>']
        if r["file_url"]:
            links.append(f'<a href="{html.escape(r["file_url"])}" target="_blank">Download ⬇</a>')
        if saved_copy:
            links.append(f'<a href="{html.escape(saved_copy_url(r["url"]))}" target="_blank" '
                         f'title="The Wayback Machine\'s most recent saved copy of this page">🕰 Saved copy</a>')
        st.markdown(f'<div class="links">{" ".join(links)}</div>', unsafe_allow_html=True)
        ident = ident_from_url(r["url"])
        fav_button({"url": r["url"], "title": r["title"], "source": r["source"], "date": (r.get("date") or "")[:4],
                    "ident": ident or ""}, key=f"s{uid}{key}")
        if ident:
            st.button("🕵 Open the dossier · follow the trail", key=f"d{uid}{key}", on_click=open_dossier,
                      args=(ident,), width="stretch")
        if r["doc_url"]:
            if st.button("🔎 Find my words inside", key=f"f{uid}{key}", width="stretch"):
                ss.open_doc = None if ss.open_doc == key else key
                ss.ocr_doc = None

        if ss.open_doc != key:
            return
        if not inline:                       # desktop: the passages open in the reading pane on the right
            st.caption("📖 Reading this one in the pane on the right →")
            return
        render_passages(r, uid, q_used)


def render_passages(r, uid, q_used):
    """The "find my words" passages for one document."""
    key = r["url"]
    if True:
        with st.spinner("Reading the document… big PDFs take up to a minute"):
            try:
                p = cached_passages(r["doc_url"], q_used, False, APP_CODE_VERSION)
            except Exception as e:
                p = None
                st.warning(f"Couldn't read this one, and the Wayback Machine has no saved copy "
                           f"({type(e).__name__}). Tap Open to try it on the site.")
        if p and p.get("wayback"):
            wb = p["wayback"]
            st.info(f"🕰 The original page is gone. These results come from a saved copy "
                    f"from {wb['date']} (Wayback Machine).")
            st.link_button("Open saved copy", wb["view"])
        if p and p.get("scanned"):
            st.warning(p["note"])
            if st.button("📷 Read the scanned pages (takes 1–2 minutes)", key=f"o{uid}{key}",
                         width="stretch"):
                ss.ocr_doc = key
            if ss.ocr_doc == key:
                with st.spinner("Reading scanned pages with character recognition…"):
                    try:
                        p = cached_passages(r["doc_url"], q_used, True, APP_CODE_VERSION)
                    except Exception as e:
                        st.warning(f"Character recognition failed ({type(e).__name__}).")
        if p and not p.get("scanned"):
            where = f"{p['pages']} pages" if p["pages"] else (
                "the full document" if r["doc_url"].endswith(".txt") else "the page")
            if p["hits"]:
                st.success(f"{len(p['hits'])} passage(s) mention your search · read {where}")
                if p["note"]:
                    st.caption(p["note"])
            elif p["note"]:
                st.warning(p["note"] + " Your words didn't turn up in what was read.")
            else:
                st.info(f"Read {where} — your words don't appear in the text. "
                        "The search may have matched the title or catalog entry instead.")
            for pno, text, marks in p["hits"]:
                out, last = [], 0
                for a, b in marks:
                    out += [html.escape(text[last:a]), "<mark>", html.escape(text[a:b]), "</mark>"]
                    last = b
                out.append(html.escape(text[last:]))
                tag = f'<div class="pg">PAGE {pno}</div>' if pno else ""
                st.markdown(f'<div class="passage">{tag}…{"".join(out)}…</div>', unsafe_allow_html=True)
            if p["hits"] and tr.looks_foreign(" ".join(t for _pg, t, _m in p["hits"][:6])) and tr.provider_label():
                if st.button(f"🌐 Translate these passages to English ({tr.provider_label()})", key=f"t{uid}{key}",
                             width="stretch"):
                    ss.tr_doc = key
                if ss.get("tr_doc") == key:
                    joined = "\n\n".join(t for _pg, t, _m in p["hits"][:12])
                    try:
                        text, lang = cached_translation(joined, tr.active_provider(), APP_CODE_VERSION)
                        st.markdown(f'<div class="passage"><div class="pg">MACHINE TRANSLATION'
                                    f'{" FROM " + html.escape(lang.upper()) if lang else ""}</div>'
                                    f'{html.escape(text).replace(chr(10), "<br>")}</div>', unsafe_allow_html=True)
                    except Exception as e:
                        st.caption(f"Translation didn't work just now ({type(e).__name__}).")
            if p.get("followed"):
                st.link_button("Open the PDF these came from", p["read_url"])



TAB_SEARCH, TAB_EXPLORE, TAB_ANCIENT, TAB_CORP = "🔎  Search", "🗂  Explore", "🏺  Ancient", "🏢  Corporate"
TAB_BREAKING = "🆕  Most Recent Batch"
TOPIC_LABELS = [f"{icon} {name}" for name, icon, *_ in CATEGORIES]
ss.setdefault("topic", TOPIC_LABELS[0])


def _open_topic(label):
    ss.topic = label
    ss.main_tabs = TAB_EXPLORE


def _open_ancient():
    ss.main_tabs = TAB_ANCIENT


def _open_corp():
    ss.main_tabs = TAB_CORP


def _open_mystery():
    ss.main_tabs = TAB_EXPLORE


def topic_tiles(prefix, with_ancient=False):
    """Deep-dive tiles. Tapping one opens that topic in the Explore tab."""
    with st.container(horizontal=True, wrap=True, gap="small", key=f"{prefix}-tiles"):
        for i, (name, icon, *_rest) in enumerate(CATEGORIES):
            label = f"{icon} {name}"
            sel = "sel" if (prefix == "ex" and ss.topic == label) else ""
            st.button(f"{icon}  **{name}**\n\n{TEASERS[name]}", key=f"{prefix}-tile{sel}-{i}",
                      on_click=_open_topic, args=(label,), width=164, wrap=True)
        if with_ancient:
            st.button("🏺  **Ancient Intelligence**\n\nPlots, spies and curses, 3,000 years old", key=f"{prefix}-tile-anc",
                      on_click=_open_ancient, width=164, wrap=True)
            st.button("🏢  **Corporate Secrets**\n\nTobacco, opioids, Enron: the memos they hid", key=f"{prefix}-tile-corp",
                      on_click=_open_corp, width=164, wrap=True)


def _pdb_random():
    from datetime import date, timedelta
    a, b = date.fromisoformat(sources.PDB_FIRST), date.fromisoformat(sources.PDB_LAST)
    ss.pdb_day = a + timedelta(days=random.randint(0, (b - a).days))


def pdb_block():
    """Pick a date, read the President's Daily Brief from that morning."""
    from datetime import date
    st.markdown('<div class="intro">The CIA’s top-secret morning briefing for the president. About 4,000 '
                'have been declassified, from <b>June 1961 to January 1977</b> (Kennedy, Johnson, Nixon, '
                'Ford). Pick a date — your birthday, the day Nixon resigned (Aug 9, 1974), the fall of Saigon '
                '(Apr 30, 1975) — and read what the president was told. Kennedy’s were called the '
                '“President’s Intelligence Checklist” and are fewer.</div>',
                unsafe_allow_html=True)
    ss.setdefault("pdb_day", date(1965, 5, 15))
    c1, c2 = st.columns([3, 2], vertical_alignment="bottom")
    c1.date_input("Date", key="pdb_day", min_value=date.fromisoformat(sources.PDB_FIRST),
                  max_value=date.fromisoformat(sources.PDB_LAST), format="MM/DD/YYYY")
    c2.button("🎲 Random day", on_click=_pdb_random, width="stretch")
    day = ss.pdb_day.isoformat()
    with st.spinner("Pulling the briefs…"):
        try:
            briefs = cached_pdb(day, APP_CODE_VERSION)
        except Exception:
            briefs = None
    if briefs is None:
        st.caption("The CIA files didn't answer just now. Try again in a minute.")
        return
    if not briefs:
        st.info("No brief was released for the days around that date. Try another date, or 🎲 Random day.")
        return
    st.markdown(f'<div class="sect">BRIEFS CLOSEST TO {ss.pdb_day.strftime("%B %-d, %Y").upper()} · {len(briefs)}</div>',
                unsafe_allow_html=True)
    for i, r in enumerate(briefs):
        render_result(r, f"pdb{i}", query=None)


def _brief_date(r):
    """Full date from a brief's title ("... DAILY BRIEF 4 OCTOBER 1966"), or None."""
    from datetime import datetime
    m = re.search(r"(\d{1,2})\s+([A-Z]{3})[A-Z]*\.?,?\s+(\d{4})", r["title"].upper())
    try:
        return datetime.strptime(f"{m[1]} {m[2]} {m[3]}", "%d %b %Y").date() if m else None
    except ValueError:
        return None


def _open_pdb_at(d):
    ss.topic = TOPIC_LABELS[[c[0] for c in CATEGORIES].index("Presidential Daily Briefs")]
    if d:
        ss.pdb_day = d
    ss.main_tabs = TAB_EXPLORE


def on_this_day_card():
    """Home-page card: the President's Daily Brief from today's date in a past year."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    today = datetime.now(ZoneInfo("America/New_York")).date()
    try:
        briefs = cached_this_day(today.month, today.day, APP_CODE_VERSION)
    except Exception:
        return
    if not briefs:
        return
    r = random.Random(today.isoformat()).choice(briefs)     # same pick all day, new one tomorrow
    rolled = ss.get("otd_roll")
    if rolled:                                               # 🎲 a brief from a random day instead
        r = rolled
    d = _brief_date(r)
    yr = d.year if d else (r["date"] or "")
    if rolled:
        head = f"🎲 A RANDOM DAY · {d.strftime('%B %-d, %Y').upper() if d else yr}"
    else:
        head = f"📜 ON THIS DAY · {today.strftime('%B %-d').upper()}, {yr}"
    st.markdown(f'<div class="sect">{head}</div>', unsafe_allow_html=True)
    ident = ident_from_url(r["url"])
    topics = (r["snippet"].replace("In this brief: ", "").split(" · ") if r["snippet"].startswith("In this brief") else [])
    if ident and len(topics) < 2:
        try:
            topics = cached_dossier(ident, APP_CODE_VERSION).get("brief_topics") or topics
        except Exception:
            pass
    topics = [t for t in topics if t][:6]
    with st.container(border=True, key="otd-box"):
        nice_title = re.sub(r"'S\b", "’s", r["title"].title())
        st.markdown(f'<div class="otd-h">🔒 WHAT THE CIA TOLD THE PRESIDENT THAT MORNING</div>'
                    f'<div class="otd-t">{html.escape(nice_title)}</div>', unsafe_allow_html=True)
        if ident:
            st.button("🕵 Open the brief", key="otd-open", on_click=open_dossier, args=(ident,),
                      type="primary", width="stretch")
        if topics:
            st.markdown('<div class="otd-x">In this brief · tap a place to dig into what was happening there</div>',
                        unsafe_allow_html=True)
            with st.container(horizontal=True, wrap=True, gap="small", key="otd-places"):
                for i, t in enumerate(topics):
                    q = f"{t} {yr}" if yr else t
                    st.button(f"🌍 {t}", key=f"otd-place-{i}", on_click=follow_term, args=(q,))
        with st.container(horizontal=True, gap="small", key="otd-actions"):
            st.button("🎲 Roll another date", key="otd-roll", on_click=_roll_brief, type="tertiary")
            if rolled:
                st.button("↩ Back to today", key="otd-today", on_click=lambda: ss.pop("otd_roll", None), type="tertiary")
    st.button("📜 Pick any date", key="otd-more", on_click=_open_pdb_at, args=(d,), width="stretch")


def _roll_brief():
    """Swap in the brief from a random day of the released run."""
    from datetime import date, timedelta
    a, b = date.fromisoformat(sources.PDB_FIRST), date.fromisoformat(sources.PDB_LAST)
    for _ in range(4):                       # a few tries in case a date has no brief nearby
        day = a + timedelta(days=random.randint(0, (b - a).days))
        try:
            got = cached_pdb(day.isoformat(), APP_CODE_VERSION)
        except Exception:
            got = []
        if got:
            ss.otd_roll = got[0]
            return


@st.cache_data(ttl=7 * 24 * 3600, show_spinner=False, max_entries=60)
def cached_wiki_day(d, v=APP_CODE_VERSION):
    return newsday.wiki_day(d)


@st.cache_data(ttl=7 * 24 * 3600, show_spinner=False, max_entries=60)
def cached_nyt(d, v=APP_CODE_VERSION):
    return newsday.nyt_front(d)


@st.cache_data(ttl=7 * 24 * 3600, show_spinner=False, max_entries=60)
def cached_public(d, topics, v=APP_CODE_VERSION):
    return newsday.public_on_topics(d, list(topics))


@st.cache_data(ttl=7 * 24 * 3600, show_spinner=False, max_entries=200)
def cached_nyt_topic(d, topic, v=APP_CODE_VERSION):
    return newsday.nyt_on_topic(d, topic)


def news_day(d):
    """Front-page headlines (New York Times, when a key is set) or Wikipedia's record of the day."""
    if not d:
        st.caption("No date to match.")
        return
    heads = []
    if newsday.nyt_available():
        try:
            heads = cached_nyt(d, APP_CODE_VERSION)
        except Exception:
            heads = []
    if heads:
        rows = "".join(f'<a class="otd-n" href="{html.escape(u)}" target="_blank">“{html.escape(h)}”</a>' for h, u in heads)
        st.markdown(f'<div class="otd-list">{rows}</div><div class="otd-src">Front page, The New York Times, '
                    f'{d.strftime("%B %-d, %Y")}</div>', unsafe_allow_html=True)
        return
    try:
        events = cached_wiki_day(d, APP_CODE_VERSION)
    except Exception:
        events = []
    if events:
        rows = "".join(f'<div class="otd-n">• {html.escape(e)}</div>' for e in events)
        url = "https://en.wikipedia.org/wiki/" + d.strftime("%B_%Y") + "#" + d.strftime("%B_") + str(d.day) + "," + d.strftime("_%Y")
        st.markdown(f'<div class="otd-list">{rows}</div><div class="otd-src">The day’s news, from '
                    f'<a href="{html.escape(url)}" target="_blank">Wikipedia’s day-by-day record</a></div>',
                    unsafe_allow_html=True)
    else:
        st.caption("No news record found for that day.")


def when_where(rows, query):
    """Timeline (decades) and map (countries named) for a set of results; both filter the list."""
    fkey = str(__import__("zlib").crc32(query.encode()))
    decades = [geo.decade_of(r["date"]) for r in rows]
    counts = {}
    for d in decades:
        if d:
            counts[d] = counts.get(d, 0) + 1
    places = [geo.countries_in(r["title"] + " " + r["snippet"]) for r in rows]
    ctry = {}
    for p in places:
        for iso, name in p.items():
            c = ctry.setdefault(iso, [name, 0])
            c[1] += 1
    if len(counts) >= 2:
        st.markdown('<div class="ww-head">🕰 WHEN · tap a decade</div>', unsafe_allow_html=True)
        import altair as alt
        import pandas as pd
        df = pd.DataFrame(sorted(counts.items()), columns=["Decade", "Documents"])
        chart = (alt.Chart(df).mark_bar(color="#c8a96e", cornerRadiusTopLeft=2, cornerRadiusTopRight=2)
                 .encode(x=alt.X("Decade:N", sort=None, title=None, axis=alt.Axis(labelAngle=0, labelColor="#b9ab8c")),
                         y=alt.Y("Documents:Q", title=None, axis=None), tooltip=["Decade", "Documents"])
                 .properties(height=60).configure_view(strokeWidth=0).configure(background="transparent"))
        st.altair_chart(chart, width="stretch")
        pick = st.pills("Decade", [f"{d} ({n})" for d, n in sorted(counts.items())], key=f"dec-{fkey}",
                        label_visibility="collapsed")
        if pick:
            want = pick.split(" ")[0]
            rows = [r for r, d in zip(rows, decades) if d == want]
            places = [p for p, d in zip(places, decades) if d == want]
    if ctry:
        top = sorted(ctry.items(), key=lambda kv: -kv[1][1])
        st.markdown(f'<div class="ww-head">🌍 WHERE · {len(ctry)} countr{"y" if len(ctry) == 1 else "ies"} named · tap one</div>',
                    unsafe_allow_html=True)
        pickc = st.pills("Country", [f"{v[0]} ({v[1]})" for _iso, v in top[:10]], key=f"cty-{fkey}",
                         label_visibility="collapsed")
        with st.expander("Show the map"):
            try:
                import plotly.graph_objects as go
                fig = go.Figure(go.Choropleth(
                    locations=[iso for iso, _v in top], z=[v[1] for _iso, v in top], text=[v[0] for _iso, v in top],
                    colorscale=[[0, "#4a3d22"], [1, "#e8c77a"]], showscale=False, marker_line_color="#0d0d0d",
                    marker_line_width=0.5, hovertemplate="%{text}: %{z} document(s)<extra></extra>"))
                fig.update_geos(showframe=False, showcoastlines=False, showcountries=True, countrycolor="#2a2a2a",
                                landcolor="#1c1c1c", bgcolor="rgba(0,0,0,0)", projection_type="natural earth")
                fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=260, paper_bgcolor="rgba(0,0,0,0)",
                                  dragmode=False)
                st.plotly_chart(fig, width="stretch", config={"displayModeBar": False, "scrollZoom": False})
            except Exception:
                st.caption("The map couldn't be drawn just now.")
            st.caption("Based on country and city names in each result's title and summary.")
        if pickc:
            name = pickc.rsplit(" (", 1)[0]
            rows = [r for r, p in zip(rows, places) if name in p.values()]
    return rows


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def cached_fresh(v=APP_CODE_VERSION):
    out = {}
    for name, fn in (("FBI Vault · recently added", extras.fbi_recent),
                     ("National Security Archive · newest postings", extras.gwu_recent)):
        try:
            out[name] = fn()
        except Exception:
            out[name] = []
    return out


def fresh_releases():
    fresh = cached_fresh(APP_CODE_VERSION)
    if not any(fresh.values()):
        return
    with st.expander("🆕 Newly released files"):
        for name, items in fresh.items():
            if not items:
                continue
            st.markdown(f'<div class="exp-sub">{html.escape(name.upper())}</div>', unsafe_allow_html=True)
            rows = "".join(f'<a class="exp-link" href="{html.escape(i["url"])}" target="_blank">{html.escape(i["title"][:110])}'
                           + (f' · {html.escape(i["date"])}' if i.get("date") else "") + " ↗</a>" for i in items)
            st.markdown(f'<div class="exp-links">{rows}</div>', unsafe_allow_html=True)


NARA_HIGHLIGHTS = [
    ("🎯", "The JFK files", "CIA, FBI and Warren Commission files, released as recently as 2025.", "Lee Harvey Oswald",
     ["Kennedy motorcade Dallas photograph", "Lee Harvey Oswald photograph", "John F. Kennedy photograph"]),
    ("📼", "Nixon's tapes", "Thousands of hours Nixon secretly taped in the White House.", "Nixon White House tapes",
     ["Nixon Oval Office photograph", "President Nixon photograph", "Nixon White House tapes"]),
    ("📄", "Pentagon Papers", "The secret Vietnam War history, fully declassified in 2011.", "Pentagon Papers",
     ["Vietnam War photograph", "Vietnam soldiers helicopter photograph", "Pentagon Papers"]),
    ("🕊", "RFK & MLK files", "Assassination records opened in 2025.", "Robert F. Kennedy assassination",
     ["Robert F. Kennedy photograph", "Martin Luther King photograph", "Robert F. Kennedy assassination"]),
    ("🛸", "UFO records", "The government UFO records Congress ordered gathered.", "unidentified anomalous phenomena",
     ["unidentified flying object photograph", "Project Blue Book", "unidentified anomalous phenomena"]),
    ("🎖", "World War II", "Military files and captured German records.", "captured German records",
     ["World War II photograph", "D-Day Normandy photograph", "captured German records"]),
]


@st.cache_data(ttl=24 * 3600, show_spinner=False, max_entries=10)
def cached_nara_samples(v=APP_CODE_VERSION):
    """One live photo per highlight tile, straight from the National Archives. Missing ones are just left out."""
    from concurrent.futures import ThreadPoolExecutor

    def one(queries):
        fallback, good = None, []
        for qq in queries:
            try:
                rows = [r for r in sources.search_nara(qq, limit=25, online_first=False) if r.get("image")]
            except Exception:
                continue
            rows.sort(key=lambda r: not r.get("photo"))          # real photographs before scanned paperwork
            for r in rows[:8]:
                ok = sources.image_is_interesting(r["image"])    # skip blank folder covers and empty pages
                if ok is None and fallback is None:
                    fallback = r                                 # couldn't check it: keep as a backup
                if ok and r["image"] not in {g["img"] for g in good}:
                    good.append({"img": r["image"], "title": r["title"], "url": r["url"], "date": r.get("date", "")})
                if len(good) >= 4:
                    return good
        if not good and fallback:
            r = fallback
            good.append({"img": r["image"], "title": r["title"], "url": r["url"], "date": r.get("date", "")})
        return good
    with ThreadPoolExecutor(6) as ex:
        return list(ex.map(one, [h[4] for h in NARA_HIGHLIGHTS]))


@st.cache_data(ttl=6 * 3600, show_spinner=False, max_entries=60)
def cached_nara(q, v=APP_CODE_VERSION):
    return sources.search_nara(q, limit=15)


def _nara_go(q):
    ss.nara_q = q
    ss.scroll_to = ".st-key-nara-box"


def nara_box():
    """The National Archives in its own spotlight box, with its own search."""
    if not sources.NARA_ON:
        return
    with st.container(border=True, key="nara-box"):
        st.markdown('<div class="nara-kicker">🏛 THE NATIONAL ARCHIVES</div>'
                    '<div class="nara-title">The nation’s attic: 13 billion pages and counting</div>'
                    '<div class="intro">Washington’s official keeper of government records, from the Constitution '
                    'to the JFK files. Search it on its own here.</div>', unsafe_allow_html=True)
        with st.form("nara-form", border=False):
            nq = st.text_input("Search the National Archives", value=ss.get("nara_q", ""), label_visibility="collapsed",
                               placeholder="Search the National Archives…")
            if st.form_submit_button("🏛 Search the National Archives", width="stretch"):
                ss.nara_q = sources.normalize_query(nq)
        if not ss.get("nara_q"):
            st.markdown('<div class="exp-sub">WHAT’S INSIDE · tap one</div>', unsafe_allow_html=True)
            try:
                cands = cached_nara_samples(APP_CODE_VERSION)
            except Exception:
                cands = [[] for _ in NARA_HIGHLIGHTS]
            seed = ss.get("nara_seed", 0)
            samples = [(c[(seed + i) % len(c)] if c else None) for i, c in enumerate(cands)]
            if any(len(c) > 1 for c in cands):
                st.button("🔄 New photos", key="nara-reroll", type="tertiary",
                          on_click=lambda: ss.__setitem__("nara_seed", ss.get("nara_seed", 0) + 1))
            with st.container(horizontal=True, wrap=True, gap="small", key="nara-tiles"):
                for i, (icon, name, blurb, q, _qs) in enumerate(NARA_HIGHLIGHTS):
                    smp = samples[i] if i < len(samples) else None
                    with st.container(width=140, gap=None, key=f"nara-cell-{i}"):
                        if smp:
                            yr = f" · {smp['date']}" if smp.get("date") else ""
                            st.markdown(f'<a class="nara-photo" href="{html.escape(smp["url"])}" target="_blank" '
                                        f'title="{html.escape(smp["title"])}"><img src="{html.escape(smp["img"])}" '
                                        f'alt="" loading="lazy"><span>📷 {html.escape(smp["title"][:60])}{yr}</span></a>',
                                        unsafe_allow_html=True)
                        st.button(f"{icon}  **{name}**\n\n{blurb}", key=f"nara-tile-{i}", on_click=_nara_go,
                                  args=(q,), width="stretch", wrap=True)
            return
        q = ss.nara_q
        nara_err = ""
        with st.spinner("Searching the National Archives…"):
            try:
                rows = cached_nara(q, APP_CODE_VERSION)
            except Exception as e:
                rows, nara_err = None, f"{type(e).__name__}: {str(e)[:400]}"
        top = st.columns([4, 1], vertical_alignment="center")
        top[0].markdown(f'<div class="sect">NATIONAL ARCHIVES · “{html.escape(q)}”'
                        f'{" · " + str(len(rows)) if rows is not None else ""}</div>', unsafe_allow_html=True)
        top[1].button("✕ Clear", key="nara-clear", on_click=lambda: ss.pop("nara_q", None), type="tertiary")
        if rows is None:
            st.info("The National Archives' search service isn't answering the app right now, so this search "
                    "opens on their own website instead.")
            st.link_button(f"🏛 Search “{q}” on the National Archives website",
                           "https://catalog.archives.gov/search?q=" + urllib.parse.quote(q), type="primary",
                           width="stretch")
            if nara_err:
                with st.expander("Details for troubleshooting"):
                    st.caption(nara_err)
            return
        if not rows:
            st.caption("Nothing came back. Try fewer or different words.")
        online = sum(1 for r in rows if r.get("online"))
        if rows:
            st.caption(f"{online} of {len(rows)} have the document itself online; the rest are catalog entries "
                       "(the record exists, but you'd request it from the Archives).")
        for i, r in enumerate(rows):
            render_result(r, f"na{i}", query=q)
        st.link_button(f"See everything on the National Archives site for “{q}”",
                       "https://catalog.archives.gov/search?q=" + urllib.parse.quote(q), width="stretch")

def _fav_row(f, i):
    with st.container(horizontal=True, vertical_alignment="center", gap="small", key=f"fav-row-{i}"):
        meta = " · ".join(x for x in (f.get("source"), f.get("date")) if x)
        st.markdown(f'<div class="fav-t"><a href="{html.escape(f["url"])}" target="_blank">'
                    f'{html.escape(f.get("title") or f["url"])}</a><span>{html.escape(meta)}</span></div>',
                    unsafe_allow_html=True)
        if f.get("ident"):
            st.button("🕵", key=f"fav-open-{i}", on_click=open_dossier, args=(f["ident"],), type="tertiary",
                      help="Open the dossier")
        st.button("✕", key=f"fav-del-{i}", on_click=toggle_fav, args=(f,), type="tertiary", help="Remove")


def saved_files():
    if not ss.favs:
        return
    with st.container(border=True, key="favbox"):
        st.markdown(f'<div class="fav-head">⭐ MY SAVED FILES · {len(ss.favs)}</div>', unsafe_allow_html=True)
        for i, f in enumerate(ss.favs[:4]):
            _fav_row(f, i)
        if len(ss.favs) > 4:
            with st.expander(f"Show all {len(ss.favs)}"):
                for i, f in enumerate(ss.favs[4:], start=4):
                    _fav_row(f, i)
        if ss.get("fav_storage") is False:
            st.caption("This browser won't let the app keep files (private mode?), so this list lasts only until you close the page.")
        else:
            st.caption("Saved on this device only.")


@st.cache_resource(show_spinner=False)
def nixon_index(v=APP_CODE_VERSION):
    return sources.load_nixon_index()


NIXON_FAMOUS = [("886-008", "Mar 21, 1973 · “a cancer on the presidency”"),
                ("779-002", "Sep 15, 1972 · Dean praised"),
                ("865-014", "Feb 28, 1973 · Dean and the Ervin Committee"),
                ("878-014", "Mar 13, 1973 · hush money"),
                ("421-018", "Mar 21, 1973 · evening strategy"),
                ("422-033", "Mar 22, 1973 · Mitchell joins"),
                ("897-004", "Apr 16, 1973 · morning, Dean"),
                ("427-010", "Apr 16, 1973 · afternoon, Dean")]
NIXON_TRY = ["Jewish", "Kissinger", "\"Pentagon Papers\"", "Hoover", "Elvis", "Mao"]


def _nixon_go(q):
    ss.nixon_q = q


def _hl(text, marks):
    out, last = [], 0
    for a, b in marks:
        if a < last:
            continue
        out += [html.escape(text[last:a]), "<mark>", html.escape(text[a:b]), "</mark>"]
        last = b
    out.append(html.escape(text[last:]))
    return "".join(out)


@st.cache_data(show_spinner=False, max_entries=200)
def nixon_subtitles(conv, v=APP_CODE_VERSION):
    """Machine subtitles for a conversation, if they've been made (data/transcripts/<conv>.json)."""
    import json
    import os
    p = os.path.join(os.path.dirname(os.path.abspath(sources.__file__)), "data", "transcripts", f"{conv}.json")
    if not os.path.exists(p):
        return None
    with open(p) as f:
        d = json.load(f)
    lines, last = [], ""
    for sg in d.get("segments", []):
        t = (sg.get("text") or "").strip()
        if not re.search(r"[A-Za-z]{2}", t) or t == last or re.search(r"(?i)president nixon speaking with staff|oval office conversation, 1973", t):
            # drop "..." filler, stutter repeats, and echoes of the hint given to the speech software
            continue
        last = t
        lines.append((sg["start"], t, sg.get("conf", 0)))
    return {"meta": d.get("meta", {}), "lines": lines}


@st.cache_resource
def _sub_requests():
    return {}                # conversation -> time asked (shared by everyone, survives reruns)


def _ask_subtitles(conv):
    import time as _t
    try:
        sources.request_subtitles(conv)
        _sub_requests()[conv] = _t.time()
        ss[f"subreq-{conv}"] = "ok"
    except Exception as e:
        ss[f"subreq-{conv}"] = f"{type(e).__name__}: {e}"


@st.cache_data(show_spinner=False)
def hjc_transcripts(v=APP_CODE_VERSION):
    import json
    import os
    p = os.path.join(os.path.dirname(os.path.abspath(sources.__file__)), "data", "hjc1974.json")
    if not os.path.exists(p):
        return {}
    with open(p) as f:
        return json.load(f)


def transcript_panel(conv, q, key):
    t = hjc_transcripts(APP_CODE_VERSION).get(conv)
    if not t:
        return
    words = [re.sub(r"(ish|ies|es|s)$", "", w, flags=re.I) for w in re.findall(r"[A-Za-z']{3,}", q)]
    pat = re.compile(r"\b(" + "|".join(re.escape(w) for w in words) + r")\w{0,4}", re.I) if words else None
    with st.expander("📜 Transcript excerpts · House Judiciary Committee, 1974", expanded=False):
        st.caption("Real transcripts made by the impeachment inquiry staff in 1974, shown passage by passage. "
                   "Toggle to see how the same passages read in Nixon's own edited White House version.")
        side = st.toggle("Show Nixon's White House version instead", key=f"{key}-wh")
        rows = t["white_house" if side else "committee"]
        out = []
        for r in rows:
            txt = html.escape(r["text"]).replace("\n", "<br>")
            if pat:
                txt = pat.sub(lambda m: f"<mark>{m.group(0)}</mark>", txt)
            out.append(f'<div class="hjc-p"><span>{html.escape(r["ref"])} · <a href="{html.escape(t["url"])}#page={r["pdf_page"]}" '
                       f'target="_blank">see original page</a></span><p>{txt}</p></div>')
        st.markdown('<div class="subs">' + "".join(out) + "</div>", unsafe_allow_html=True)
        st.caption(f"Source: {t['source']}. Public domain. The scan's line breaks sometimes jumble overlapping "
                   "speakers; tap “see original page” to read it as printed.")


def subtitle_panel(conv, q, around_min, key):
    import time as _t
    sub = nixon_subtitles(conv, APP_CODE_VERSION)
    if not sub:
        if not (sources.subtitles_can_request() and sources.nixon_audio_online(conv)):
            return
        asked = _sub_requests().get(conv)
        msg = ss.get(f"subreq-{conv}")
        if asked and _t.time() - asked < 4 * 3600:
            st.caption(f"📝 Subtitles for {conv} are being made (about as long as the tape itself). "
                       "They'll appear here automatically when ready.")
        elif msg and msg != "ok":
            st.caption(f"Couldn't request subtitles: {msg}")
        else:
            st.button(f"📝 Make subtitles for {conv}", key=f"{key}-make", on_click=_ask_subtitles, args=(conv,),
                      type="tertiary", help="Machine subtitles from the tape audio. Takes about as long as the conversation.")
        return
    words = [w for w in re.findall(r"[A-Za-z']{3,}", q)]
    stem = [re.sub(r"(ish|ies|es|s)$", "", w, flags=re.I) for w in words]
    pat = re.compile(r"\b(" + "|".join(re.escape(w) for w in stem) + r")\w{0,4}", re.I) if stem else None
    with st.expander("🎧 Listen with subtitles · machine-made, unverified", expanded=False):
        st.caption("Subtitles are made by speech-recognition software from the tape audio. Expect mistakes; "
                   "never quote a line without listening yourself. Tap any line to jump there. Faded lines are least certain.")
        audio = (sub.get("meta") or {}).get("audio", "")
        start_at = max(0, (around_min - 1) * 60) if around_min else 0
        rows = []
        for i, (start, t, conf) in enumerate(sub["lines"]):
            txt = html.escape(t)
            if pat:
                txt = pat.sub(lambda m: f"<mark>{m.group(0)}</mark>", txt)
            rows.append(f'<div class="l{" low" if conf < -0.6 else ""}" data-t="{start}"><span>{int(start // 60)}:'
                        f'{int(start % 60):02d}</span><p>{txt}</p></div>')
        player = f"""<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><style>
body{{margin:0;background:#120f0b;color:#e8dcc2;font:15px/1.4 -apple-system,Segoe UI,Roboto,sans-serif}}
audio{{width:100%;margin:0 0 6px;filter:sepia(.2)}}
#s{{height:300px;overflow-y:auto;border-left:3px solid #7a5a3a;padding:0 6px 0 8px}}
.l{{display:flex;gap:9px;padding:3px 4px;border-radius:4px;cursor:pointer}}
.l span{{font:600 11px 'Courier New',monospace;color:#d9a066;min-width:38px;padding-top:2px}}
.l p{{margin:0}}.l.low p{{opacity:.45}}
.l.on{{background:#3a2c18}}.l.on p{{color:#fff3d6;opacity:1}}
mark{{background:#c8a96e;color:#120f0b;border-radius:2px;padding:0 2px}}
#g{{font:12px sans-serif;color:#b9a77f;margin:2px 0 6px}}
</style></head><body>
{f'<audio id="a" controls preload="metadata" src="{html.escape(audio)}"></audio>' if audio else ""}
<div id="g">{"Starts about a minute before the moment you searched for. " if around_min else ""}{"" if audio else "Audio link not available for this tape. "}</div>
<div id="s">{"".join(rows)}</div>
<script>
var a=document.getElementById('a'), L=[].slice.call(document.querySelectorAll('.l')), cur=-1, S=document.getElementById('s');
function go(t){{ if(!a) return; a.currentTime=t; a.play(); }}
L.forEach(function(el){{ el.onclick=function(){{ var t=parseFloat(el.dataset.t); mark(t); go(t); }}; }});
function show(){{ if(cur>=0 && S.clientHeight>0) S.scrollTop = L[cur].offsetTop - S.offsetTop - 110; }}
function mark(t){{ var i=-1; for(var k=0;k<L.length;k++){{ if(parseFloat(L[k].dataset.t)<=t) i=k; else break; }}
  if(i!==cur){{ if(cur>=0) L[cur].classList.remove('on'); cur=i; if(i>=0) L[i].classList.add('on'); show(); }} }}
if(window.ResizeObserver) new ResizeObserver(show).observe(S);
window.addEventListener('resize', show);
if(a){{ a.addEventListener('loadedmetadata', function(){{ if({start_at}>0) a.currentTime={start_at}; mark(a.currentTime); }});
        a.addEventListener('timeupdate', function(){{ mark(a.currentTime); }}); }}
else {{ mark({start_at}); }}
setTimeout(function(){{ mark({start_at}); }}, 50);
</script></body></html>"""
        st.iframe(player, height=420)


def nixon_box():
    """Search inside the Nixon White House Tape Subject Logs (index built monthly by GitHub Actions)."""
    idx = nixon_index(APP_CODE_VERSION)
    with st.container(border=True, key="nixon-box"):
        n = (idx or {}).get("meta", {}).get("with_text", 0)
        st.markdown('<div class="nixon-kicker">📼 THE NIXON TAPES</div>'
                    '<div class="nara-title">What was said in Nixon’s Oval Office</div>'
                    '<div class="intro">Nixon secretly recorded about 3,700 hours of conversations. Search the '
                    'official logs that outline every conversation: who was there, when, and what they discussed.'
                    + (f' <b>{n:,} tapes indexed.</b>' if n else "") + '</div>', unsafe_allow_html=True)
        if not idx or not n:
            st.caption("The tape index is being built. Check back shortly.")
            return
        with st.form("nixon-form", border=False):
            _shown = ss.get("nixon_q", "")
            nq = st.text_input("Search the Nixon tapes", value="" if _shown.startswith("conv:") else _shown, label_visibility="collapsed",
                               placeholder="A name, place or topic…")
            if st.form_submit_button("📼 Search the tapes", width="stretch"):
                ss.nixon_q = nq.strip()
        q = ss.get("nixon_q", "")
        if not q:
            with st.container(horizontal=True, wrap=True, gap="small", key="nixon-try"):
                for i, t in enumerate(NIXON_TRY):
                    st.button(t.strip('"'), key=f"nixon-try-{i}", on_click=_nixon_go, args=(t,))
            if hjc_transcripts(APP_CODE_VERSION):
                st.markdown('<div class="exp-sub">📜 THE WATERGATE CONVERSATIONS · with transcripts</div>',
                            unsafe_allow_html=True)
                with st.container(horizontal=True, wrap=True, gap="small", key="nixon-famous"):
                    for i, (cid, lab) in enumerate(NIXON_FAMOUS):
                        st.button(lab, key=f"nixon-fam-{i}", on_click=_nixon_go, args=(f"conv:{cid}",))
            return
        if q.startswith("conv:"):
            one = sources.nixon_conversation(idx, q[5:])
            lab = (hjc_transcripts(APP_CODE_VERSION).get(q[5:]) or {}).get("label")
            if one and lab:
                one["snips"][0]["who"] = lab
            rows = [one] if one else []
            q = ""
        else:
            rows = sources.search_nixon_logs(idx, q, limit=40)
        top = st.columns([4, 1], vertical_alignment="center")
        total = sum(r["count"] for r in rows)
        top[0].markdown(f'<div class="sect">NIXON TAPES · “{html.escape(q or "conversation " + ss.nixon_q[5:])}” · {len(rows)} tape'
                        f'{"" if len(rows) == 1 else "s"}{" (top 40)" if len(rows) == 40 else ""}</div>',
                        unsafe_allow_html=True)
        top[1].button("✕ Clear", key="nixon-clear", on_click=lambda: ss.pop("nixon_q", None), type="tertiary")
        if not rows:
            st.caption("Not in the logs. They summarize each conversation in a few words, so try a name or a "
                       "broader topic.")
            return
        st.caption((f"{total} mention{'s' if total != 1 else ''} in the logs. " if q else "")
                   + "The logs outline each conversation; "
                   "they aren't word-for-word transcripts. Open a conversation to listen, where audio is online.")
        for i, r in enumerate(rows):
            with st.container(border=True, key=f"nixon-r-{i}"):
                first = r["snips"][0]
                cnt = f' · {r["count"]} mention{"s" if r["count"] != 1 else ""}' if r["count"] else ""
                st.markdown(f'<div class="src">Tape {r["tape"]} · {html.escape(r["group"])}{cnt}</div>',
                            unsafe_allow_html=True)
                subbed = set()
                for j, sn in enumerate(r["snips"]):
                    head = " · ".join(x for x in (f"Conversation {sn['conv']}" if sn["conv"] else "", sn["date"]) if x)
                    link = (f'<a href="{html.escape(sn["conv_url"])}" target="_blank">{html.escape(head)} ↗</a>'
                            if sn.get("conv_url") and head else html.escape(head))
                    st.markdown((f'<div class="res-title" style="font-size:1rem">{link}</div>' if head else "")
                                + (f'<div class="meta">{html.escape(sn["who"])}</div>' if sn["who"] else "")
                                + (f'<div class="nixon-cue">🎧 {html.escape(sn["cue"])} <span>(estimate: the log lists '
                                   f'topics in the order they came up)</span></div>' if sn.get("cue") else "")
                                + f'<div class="passage">{"…" if sn["lead"] else ""}{_hl(sn["text"], sn["marks"])}'
                                  f'{"…" if sn["tail"] else ""}</div>', unsafe_allow_html=True)
                    if sn["conv"] and sn["conv"] not in subbed:
                        subbed.add(sn["conv"])
                        if sn.get("pub"):
                            st.markdown(f'<div class="nixon-pub">📜 A published transcript exists. The log says: '
                                        f'<i>{html.escape(sn["pub"][:260])}</i></div>', unsafe_allow_html=True)
                        transcript_panel(sn["conv"], q, key=f"hjc-{i}-{j}")
                        mm = re.search(r"minute (\d+)", sn.get("cue") or "")
                        subtitle_panel(sn["conv"], q, int(mm.group(1)) if mm else None, key=f"sub-{i}-{j}")
                links = [f'<a href="{html.escape(r["page"])}" target="_blank">Tape {r["tape"]} page ↗</a>']
                if r.get("pdf"):
                    links.append(f'<a href="{html.escape(r["pdf"])}" target="_blank">Full log (PDF) ⬇</a>')
                st.markdown(f'<div class="links">{" ".join(links)}</div>', unsafe_allow_html=True)
                fav_button({"url": (first.get("conv_url") or r["page"]),
                            "title": f"Nixon tape {first['conv'] or r['tape']}" + (f" · {first['date']}" if first["date"] else ""),
                            "source": "Nixon Library", "date": (re.findall(r"\d{4}", first["date"] or "") or [""])[0]},
                           key=f"nixon-fav-{i}")



# ── The UFO Files ─────────────────────────────────────────────────────────────────────────────────
@st.cache_data(ttl=12 * 3600, show_spinner=False)
def ufo_records(v=APP_CODE_VERSION):
    return sources.load_ufo_records()


@st.cache_data(show_spinner=False)
def bluebook(v=APP_CODE_VERSION):
    return sources.load_bluebook()


@st.cache_data(ttl=7 * 24 * 3600, show_spinner=False, max_entries=200)
def cached_bluebook_text(ident, v=APP_CODE_VERSION):
    return sources.bluebook_text(ident)


@st.cache_data(show_spinner=False)
def cia_ufo(v=APP_CODE_VERSION):
    import json
    try:
        with open(os.path.join(os.path.dirname(__file__), "data", "cia_ufo.json")) as f:
            return json.load(f)
    except Exception:
        return []


@st.cache_data(show_spinner=False)
def nara_uap(v=APP_CODE_VERSION):
    import json
    try:
        with open(os.path.join(os.path.dirname(__file__), "data", "nara_uap.json")) as f:
            return json.load(f)
    except Exception:
        return []


def _bb_open(ident):
    ss.bb_open = ident
    ss.scroll_to = ".st-key-ufo-box"


def bluebook_detail(r):
    with st.container(horizontal=True, vertical_alignment="center", key="bb-top"):
        st.markdown('<div class="ufo-kicker">📁 PROJECT BLUE BOOK · U.S. Air Force case file</div>', unsafe_allow_html=True)
        st.button("✕ Back", key="bb-back", on_click=lambda: ss.pop("bb_open", None), type="tertiary")
    when = f'{r["year"]}' + (f'-{r["month"]:02d}' if r.get("month") else "")
    st.markdown(f'<div class="ufo-title">{html.escape(sources.bluebook_place(r) or "Unknown place")}, {r["year"]}</div>'
                f'<div class="meta">Sighting date {html.escape(when)}'
                + (f' · {r["pages"]} pages' if r.get("pages") else "") + '</div>'
                '<div class="prov">📄 Government record · the Air Force investigation file, with witness reports</div>',
                unsafe_allow_html=True)
    url = f'https://archive.org/details/{r["id"]}'
    st.markdown(f'<a href="{url}" target="_blank"><img class="ufo-big" src="https://archive.org/services/img/{html.escape(r["id"])}" '
                'alt=""></a>', unsafe_allow_html=True)
    with st.spinner("Opening the case file…"):
        txt = cached_bluebook_text(r["id"], APP_CODE_VERSION)
    if len(txt) > 80:
        with st.expander("📄 Read the case file", expanded=True):
            st.caption("Machine-read from 1940s–60s typed forms and handwriting, so expect garbled words. "
                       "The original pages are one tap away below.")
            st.markdown('<div class="ufo-report">' + html.escape(txt).replace("\n", "<br>") + "</div>",
                        unsafe_allow_html=True)
    st.link_button("📖 Page through the original case file ↗", url, width="stretch")
    st.caption("Project Blue Book (1952–1969) was the Air Force's official UFO investigation; earlier files come from "
               "its predecessors, Projects Sign and Grudge. Copies of the National Archives microfilm, posted on the "
               "Internet Archive. Witness claims are what was reported, not findings.")


def ufo_by_id(rid):
    return next((r for r in ufo_records(APP_CODE_VERSION) if r["id"] == rid), None)


def _ufo_open(rid):
    ss.ufo_open = rid
    ss.scroll_to = ".st-key-ufo-box"


def _ufo_thumb(r):
    return r.get("thumbnailUrl") or ""


_ILLUS_RX = re.compile(r"(?i)sketch|rendering|drawing|illustration|composite|artist|artistic interpretation|forensic art")


@st.cache_data(show_spinner=False)
def dvids_posters(v=APP_CODE_VERSION):
    """Poster frames for the UFO-file videos (collected from DVIDS by tools/probes/dvids.py)."""
    import json
    try:
        with open(os.path.join(os.path.dirname(__file__), "data", "dvids_thumbs.json")) as f:
            return json.load(f)
    except Exception:
        return {}


def _ufo_visual(x):
    """The picture for a record if it is itself a picture: an image, a drawing, or a video's poster frame."""
    if x.get("dvidsVideoId"):          # audio files only have a NASA logo + waveform as a "poster"
        if x.get("type") == "AUD" or x.get("agency") == "NASA":
            return ""
        return dvids_posters(APP_CODE_VERSION).get(str(x["dvidsVideoId"])) or ""
    th = _ufo_thumb(x)
    if th and (x.get("type") == "IMG" or _ILLUS_RX.search(x.get("title", ""))):
        return th
    return ""


_CODE_RX = re.compile(r"([A-Z]{2,4})-UAP-(PR|D)\s?(\d+)(?:\s*(?:through|to|-)\s*(?:[A-Z]{2,4}-UAP-)?(?:PR|D)?\s?(\d+))?")


@st.cache_data(show_spinner=False)
def _ufo_codes(v=APP_CODE_VERSION):
    out = {}
    for r in ufo_records(APP_CODE_VERSION):
        m = re.match(r"([A-Z]{2,4}-UAP-(?:PR|D))\s?(\d+)", r["title"])
        if m:
            out[f"{m.group(1)}{int(m.group(2)):03d}"] = r["id"]
    return out


@st.cache_data(show_spinner=False, max_entries=500)
def ufo_picture(rid, v=APP_CODE_VERSION):
    """Best real picture for a case: its own image or video frame, else one from a file it cites or a related file.
    Returns (url, label) or ("", "")."""
    r = ufo_by_id(rid)
    if not r:
        return "", ""
    own = _ufo_visual(r)
    if own:
        return own, ufo_provenance(r)
    codes, cands = _ufo_codes(APP_CODE_VERSION), []
    for m in _CODE_RX.finditer(r.get("description", "")):
        a = int(m.group(3))
        b = int(m.group(4)) if m.group(4) else a
        for n in range(a, min(b, a + 8) + 1):
            i = codes.get(f"{m.group(1)}-UAP-{m.group(2)}{n:03d}")
            if i and i != rid:
                cands.append(ufo_by_id(i))
    cands += sources.ufo_related(ufo_records(APP_CODE_VERSION), r)
    cands = [x for x in cands if x and _ufo_visual(x)]
    cands.sort(key=lambda x: 1 if x.get("dvidsVideoId") else 0)   # drawings and photos beat grainy sensor frames
    if cands:
        return _ufo_visual(cands[0]), ufo_provenance(cands[0])
    return "", ""


def ufo_provenance(r):
    """What kind of evidence a UFO file is, in plain words, so a drawing never passes for a photo and a claim never
    passes for a finding."""
    t = r.get("title", "") + " " + r.get("description", "")[:400]
    if r.get("type") != "VID" and (_ILLUS_RX.search(r.get("title", "")) or
                                   (r.get("type") == "IMG" and _ILLUS_RX.search(r.get("description", "")[:200]))):
        return "🎨 Illustration from a witness report · not a photo"
    if r.get("type") == "VID" or r.get("dvidsVideoId"):
        return "🎥 Government video"
    if r.get("type") == "IMG":
        return "📷 Government image"
    if r.get("type") == "AUD":
        return "🎧 Government audio recording"
    if _ACCOUNT_RX.search(t):
        return "🗣 Witness account · not a verified finding"
    return "📄 Government record"


@st.cache_data(ttl=7 * 24 * 3600, show_spinner=False, max_entries=300)
def cached_ufo_text(rid, v=APP_CODE_VERSION):
    t = sources.ufo_text(rid)
    t = re.sub(r"(?m)^--- PAGE (\d+) ---$", r"\n[page \1]", t)
    return re.sub(r"\n{3,}", "\n\n", t).strip()


def ufo_detail(r):
    with st.container(horizontal=True, vertical_alignment="center", key="ufo-top"):
        st.markdown(f'<div class="ufo-kicker">{html.escape(sources.ufo_kind(r))} · {html.escape(r["agency"])}</div>',
                    unsafe_allow_html=True)
        st.button("✕ Back", key="ufo-back", on_click=lambda: ss.pop("ufo_open", None), type="tertiary")
    when = " · ".join(x for x in (r.get("incidentDate"), r.get("incidentLocation")) if x and x not in ("N/A", "Undated"))
    prov = ufo_provenance(r)
    st.markdown(f'<div class="ufo-title">{html.escape(r["title"])}</div>'
                + (f'<div class="meta">{html.escape(when)}</div>' if when else "")
                + f'<div class="prov">{html.escape(prov)}</div>', unsafe_allow_html=True)
    if r.get("dvidsVideoId"):
        st.iframe(f"https://www.dvidshub.net/video/embed/{r['dvidsVideoId']}", height=260)
        st.caption("Plays from DVIDS, the military's official media site.")
    elif _ufo_thumb(r):
        tag = f'<span class="img-tag">{html.escape(prov)}</span>' if prov.startswith("🎨") else ""
        st.markdown(f'<a class="img-wrap" href="{html.escape(r.get("fileUrl") or _ufo_thumb(r))}" target="_blank">{tag}<img class="ufo-big" '
                    f'src="{html.escape(_ufo_thumb(r))}" alt=""></a>', unsafe_allow_html=True)
    st.markdown(f'<div class="ufo-desc">{html.escape(r["description"])}</div>', unsafe_allow_html=True)
    if r.get("type") in ("PDF", "IMG"):
        with st.spinner("Opening the report…"):
            txt = cached_ufo_text(r["id"], APP_CODE_VERSION)
        if len(txt) > 120:
            with st.expander("📄 Read the report", expanded=r.get("type") == "PDF"):
                st.caption("Text machine-read from the released file, so expect some errors. Words the government blacked out "
                           "show as [redacted] or [illegible]. The original is linked below.")
                shown = txt[:9000]
                st.markdown('<div class="ufo-report">' + html.escape(shown).replace("\n", "<br>")
                            + ("<br><br>… <i>continues in the original</i>" if len(txt) > 9000 else "") + "</div>",
                            unsafe_allow_html=True)
    rel = sources.ufo_related(ufo_records(APP_CODE_VERSION), r)
    if rel:
        st.markdown(f'<div class="exp-sub">🗂 MORE FROM THIS CASE · {len(rel)}</div>', unsafe_allow_html=True)
        for x in rel:
            with st.container(horizontal=True, vertical_alignment="center", gap="small", key=f"ufo-rel-{r['id']}-{x['id']}"):
                st.markdown((f'<img class="ufo-rth" src="{html.escape(_ufo_thumb(x))}" alt="">' if _ufo_thumb(x) else "")
                            + f'<div class="fav-t"><b>{html.escape(sources.ufo_kind(x))}</b> {html.escape(x["title"][:90])}</div>',
                            unsafe_allow_html=True)
                st.button("Open", key=f"ufo-relo-{r['id']}-{x['id']}", on_click=_ufo_open, args=(x["id"],), type="tertiary")
    t = sources.ufo_dig_terms(r)
    qs = []
    for person in t["people"]:
        qs.append(f'"{person}" {t["words"]}')
    if t["places"]:
        qs.append(f'{t["places"][0]} {t["words"]} {t["year"]}'.strip())
    if qs:
        st.markdown('<div class="exp-sub">🔎 DIG DEEPER · search every archive</div>', unsafe_allow_html=True)
        with st.container(horizontal=True, wrap=True, gap="small", key=f"ufo-dig-{r['id']}"):
            for j, qq in enumerate(qs[:4]):
                st.button(f"🔎 {qq.replace(chr(34), '')}", key=f"ufo-dig-{r['id']}-{j}", on_click=follow_term, args=(qq,))
            if sources.NARA_ON:
                st.button(f"🏛 National Archives: {qs[0].replace(chr(34), '')}", key=f"ufo-dign-{r['id']}",
                          on_click=_nara_go, args=(qs[0].replace(chr(34), ""),))
    links = []
    if r.get("fileUrl"):
        links.append(f'<a href="{html.escape(r["fileUrl"])}" target="_blank">Open the original on war.gov ↗</a>')
    if r.get("dvidsVideoId"):
        links.append(f'<a href="https://www.dvidshub.net/video/{r["dvidsVideoId"]}" target="_blank">Watch on DVIDS ↗</a>')
    if links:
        st.markdown(f'<div class="links">{" ".join(links)}</div>', unsafe_allow_html=True)
    fav_button({"url": r.get("fileUrl") or f"https://www.war.gov/UFO/#{r['id']}", "title": r["title"],
                "source": f"UFO Files · {r['agency']}", "date": str(r.get("incidentDate") or "")[:12]}, key=f"ufo-fav-{r['id']}")
    st.caption("From the Pentagon's 2026 release of government UFO files (war.gov/UFO). The description is the government's own; "
               "the government holding an account does not mean it confirmed what the witness reported.")
    with st.expander("📤 Share this find"):
        st.code(app_link(ufo=r["id"]), language=None, wrap_lines=True)
        st.caption("This link opens straight to this file in Archive Hunter.")
        when = " · ".join(x for x in (str(r.get("incidentDate") or ""), r.get("incidentLocation") or "") if x and x != "N/A")
        hook = next((h for i, lab, h in UFO_EYEWITNESS if i == r["id"]), None)
        first = re.split(r"(?<=[.!?])\s", r["description"])[0]
        png = cached_quote_card("🛸 The UFO Files", hook or r["title"], first[:420],
                                f"{r['agency']}{' · ' + when if when else ''} · war.gov/UFO", APP_CODE_VERSION)
        st.image(png, width="stretch")
        st.download_button("⬇ Save the image to post", png, file_name=f"ufo-file-{r['id']}.png", mime="image/png",
                           key=f"ufo-card-dl-{r['id']}", width="stretch")


@st.cache_data(show_spinner=False, max_entries=200)
def cached_quote_card(kicker, headline, body, source, v=APP_CODE_VERSION):
    return extras.quote_card(kicker, headline, body, source)


_ACCOUNT_RX = re.compile(r"(?i)first-hand|firsthand|FD-302|FD-1057|narrative statement|eyewitness|witness|interview|"
                         r"debrief|statement|account of|reported observing")


@st.cache_data(ttl=12 * 3600, show_spinner=False)
def ufo_account_pool(v=APP_CODE_VERSION):
    """Every released file that is itself a written or spoken account (interviews, statements, debriefings),
    oldest first, one per case description."""
    seen, out = set(), []
    for r in ufo_records(APP_CODE_VERSION):
        if r["type"] not in ("PDF", "AUD") or not _ACCOUNT_RX.search(r["description"] + " " + r["title"]):
            continue
        if re.search(r"(?i)sketch|rendering|photo b\d|notional map", r["title"]):
            continue
        k = r["description"][:140]
        if k in seen:
            continue
        seen.add(k)
        out.append(r)
    def year(r):
        m = re.search(r"(19|20)\d\d", str(r.get("incidentDate") or ""))
        return int(m.group()) if m else 9999
    out.sort(key=year)
    return [r["id"] for r in out]


def _account_label(r):
    m = re.search(r"(19|20)\d\d", str(r.get("incidentDate") or ""))
    place = r.get("incidentLocation") or ""
    place = "" if place in ("N/A", "Various") else place.replace("Westen", "Western")
    return " · ".join(x for x in ((m.group() if m else ""), place[:30]) if x) or r["agency"]


@st.cache_data(ttl=12 * 3600, show_spinner=False)
def ufo_picture_pool(v=APP_CODE_VERSION):
    """Every image, rendering or video in the UFO files that has a written account attached (its own text or a
    related report), so a 🔄 refresh never shows a picture without the story behind it."""
    recs = ufo_records(APP_CODE_VERSION)
    out = []
    for r in recs:
        visual = r.get("dvidsVideoId") or (r.get("thumbnailUrl") and (r["type"] == "IMG" or
                                           re.search(r"(?i)sketch|rendering|photo|image|map", r["title"])))
        if not visual:
            continue
        rel = sources.ufo_related(recs, r)
        if any(x["type"] == "PDF" for x in rel):
            out.append(r["id"])
    return out


def ufo_mini(r, label, hook, key):
    th = _ufo_thumb(r) or _ufo_visual(r)          # videos: their DVIDS poster frame
    with st.container(border=True, key=f"ufo-mini-{key}"):
        ill = ufo_provenance(r).startswith("🎨")
        st.markdown((f'<div class="img-wrap">{"<span class=img-tag>🎨 Illustration</span>" if ill else ""}'
                     f'<img class="ufo-th" src="{html.escape(th)}" alt=""></div>' if th else
                     f'<div class="ufo-th ufo-noth">{"▶" if r.get("dvidsVideoId") else "🛸"}</div>')
                    + f'<div class="ufo-when">{html.escape(label)}</div><div class="ufo-hook">{html.escape(hook)}</div>',
                    unsafe_allow_html=True)
        st.button("Open the file", key=f"ufo-o-{key}", on_click=_ufo_open, args=(r["id"],), type="tertiary")


def ufo_box():
    recs = ufo_records(APP_CODE_VERSION)
    if not recs:
        return
    with st.container(border=True, key="ufo-box"):
        n = len(recs)
        nv = sum(1 for r in recs if r["type"] == "VID")
        st.markdown(f'<div class="ufo-kicker">🛸 THE UFO FILES</div>'
                    f'<div class="nara-title">What witnesses told the government</div>'
                    f'<div class="intro">In 2026 the Pentagon began releasing its UFO files: {n} records so far, including '
                    f'{nv} videos, from the military, FBI, CIA, NASA and State Department. Plus '
                    f'{len(bluebook(APP_CODE_VERSION)):,} case files from Project Blue Book, the Air Force\'s own '
                    f'UFO investigation, {len(cia_ufo(APP_CODE_VERSION)):,} CIA documents and '
                    f'{len(nara_uap(APP_CODE_VERSION)):,} records from the National Archives\' UAP collection. Pilots, agents, astronauts and ordinary people, in their own words.</div>', unsafe_allow_html=True)
        bb = bluebook(APP_CODE_VERSION)
        if ss.get("bb_open"):
            r = next((x for x in bb if x["id"] == ss.bb_open), None)
            if r:
                bluebook_detail(r)
                return
            ss.pop("bb_open", None)
        if ss.get("ufo_open"):
            r = ufo_by_id(ss.ufo_open)
            if r:
                ufo_detail(r)
                return
            ss.pop("ufo_open", None)
        accounts = ufo_account_pool(APP_CODE_VERSION)
        seed = ss.setdefault("ufo_seed", random.randrange(10 ** 6))     # a different mix on every visit
        hand = {i: (l, h) for i, l, h in UFO_EYEWITNESS}
        acc_order = list(dict.fromkeys([i for i, _l, _h in UFO_EYEWITNESS] + accounts))
        random.Random(seed).shuffle(acc_order)
        cia = cia_ufo(APP_CODE_VERSION)
        nu = nara_uap(APP_CODE_VERSION)
        vids = [r["id"] for r in ufo_records(APP_CODE_VERSION) if r.get("dvidsVideoId") and _ufo_visual(r)
                and r.get("type") == "VID"]
        stills = [r["id"] for r in ufo_records(APP_CODE_VERSION) if not r.get("dvidsVideoId") and _ufo_visual(r)]
        new_ids = [r["id"] for r in breaking_records()]
        counts = {"🆕 Most recent batch": len(new_ids), "👁 Eyewitness": len(acc_order), "🎥 Videos": len(vids), "🎨 Drawings & photos": len(stills),
                  "📁 Blue Book": len(bb), "🕵 CIA": len(cia), "🏛 National Archives": len(nu)}
        views = [k for k, v in counts.items() if v]
        st.markdown('<div class="exp-sub">BROWSE THE FILES · tap a collection</div>', unsafe_allow_html=True)
        view = st.pills("Collection", views, default="👁 Eyewitness" if "👁 Eyewitness" in views else views[0],
                        key="ufo_view", label_visibility="collapsed",
                        format_func=lambda k: f"{k} · {counts[k]:,}") or views[0]
        if view == "🆕 Most recent batch":
            npg = ss.get("ufo_new_page", 0)
            with st.container(horizontal=True, vertical_alignment="center", key="ufo-new-head"):
                st.markdown(f'<div class="exp-sub">🆕 MOST RECENT BATCH · {len(new_ids)} files</div>',
                            unsafe_allow_html=True)
                st.button("🔄 Show more", key="ufo-new-more", type="tertiary",
                          on_click=lambda: ss.__setitem__("ufo_new_page", ss.get("ufo_new_page", 0) + 1))
            with st.container(horizontal=True, gap="small", key="ufo-new-rail"):
                start = (npg * 8) % max(1, len(new_ids))
                for rid in (new_ids + new_ids)[start:start + 8]:
                    r = ufo_by_id(rid)
                    if r:
                        hook = ufo_hook(r) or (r["description"][:120] + "…")
                        ufo_mini(r, _account_label(r), hook, f"n{rid}")
        if view == "👁 Eyewitness":
            apage = ss.get("ufo_acc_page", 0)
            with st.container(horizontal=True, vertical_alignment="center", key="ufo-acc-head"):
                st.markdown(f'<div class="exp-sub">👁 EYEWITNESS · {len(acc_order)} accounts</div>',
                            unsafe_allow_html=True)
                st.button("🔄 More accounts", key="ufo-acc-more", type="tertiary",
                          on_click=lambda: ss.__setitem__("ufo_acc_page", ss.get("ufo_acc_page", 0) + 1))
            with st.container(horizontal=True, gap="small", key="ufo-rail"):
                start = (apage * 8) % max(1, len(acc_order))
                for rid in (acc_order + acc_order)[start:start + 8]:
                    r = ufo_by_id(rid)
                    if not r:
                        continue
                    if rid in hand:
                        label, hook = hand[rid]
                    elif ufo_hook(r):
                        label, hook = _account_label(r), ufo_hook(r)
                    else:
                        first = re.split(r"(?<=[.!?])\s", r["description"])[0]
                        label, hook = _account_label(r), first[:130] + ("…" if len(first) > 130 else "")
                    ufo_mini(r, label, hook, f"a{rid}")
        if view in ("🎥 Videos", "🎨 Drawings & photos"):
            is_vid = view == "🎥 Videos"
            order = vids if is_vid else stills
            random.Random(seed + (1 if is_vid else 5)).shuffle(order)
            pk = "ufo_vid_page" if is_vid else "ufo_pic_page"
            page = ss.get(pk, 0)
            start = (page * 8) % max(1, len(order))
            with st.container(horizontal=True, vertical_alignment="center", key="ufo-pics-head"):
                st.markdown(f'<div class="exp-sub">{"🎥 MILITARY & FBI VIDEO" if is_vid else "🎨 DRAWINGS & PHOTOS"} · '
                            f'{len(order)}</div>', unsafe_allow_html=True)
                st.button("🔄 Show more", key="ufo-reroll", type="tertiary",
                          on_click=lambda k=pk: ss.__setitem__(k, ss.get(k, 0) + 1))
            with st.container(horizontal=True, gap="small", key="ufo-rail2"):
                for rid in (order + order)[start:start + 8]:
                    r = ufo_by_id(rid)
                    if not r:
                        continue
                    when = " · ".join(x for x in (str(r.get("incidentDate") or ""), r.get("incidentLocation") or "")
                                      if x and x not in ("N/A", "Undated"))
                    hook = UFO_VISUAL_HOOKS.get(rid)
                    if not hook:
                        first = re.split(r"(?<=[.!?])\s", r["description"])[0]
                        hook = first[:110] + ("…" if len(first) > 110 else "")
                    ufo_mini(r, f'{sources.ufo_kind(r)} · {when}'.strip(" ·"), hook, f"p{rid}")
        if view == "📁 Blue Book" and bb:
            if bb:
                bpage = ss.get("bb_page", 0)
                border = list(range(len(bb)))
                random.Random(seed + 2).shuffle(border)
                yrs = [x["year"] for x in bb]
                with st.container(horizontal=True, vertical_alignment="center", key="bb-head"):
                    st.markdown(f'<div class="exp-sub">📁 PROJECT BLUE BOOK · {len(bb):,} Air Force case files, '
                                f'{min(yrs)}–{max(yrs)}</div>', unsafe_allow_html=True)
                    st.button("🔄 More cases", key="bb-more", type="tertiary",
                              on_click=lambda: ss.__setitem__("bb_page", ss.get("bb_page", 0) + 1))
                with st.container(horizontal=True, gap="small", key="bb-rail"):
                    start = (bpage * 8) % len(border)
                    for k in (border + border)[start:start + 8]:
                        x = bb[k]
                        with st.container(border=True, key=f"bb-mini-{x['id'][:60]}"):
                            st.markdown(f'<img class="ufo-th" src="https://archive.org/services/img/{html.escape(x["id"])}" alt="">'
                                        f'<div class="ufo-when">{x["year"]} · Air Force case file</div>'
                                        f'<div class="ufo-hook">{html.escape(sources.bluebook_place(x) or "Unknown place")}</div>',
                                        unsafe_allow_html=True)
                            st.button("Open the file", key=f"bb-o-{x['id'][:60]}", on_click=_bb_open, args=(x["id"],),
                                      type="tertiary")
        if view == "🕵 CIA":
            if cia:
                cpage = ss.get("cia_ufo_page", 0)
                corder = list(range(len(cia)))
                random.Random(seed + 3).shuffle(corder)
                with st.container(horizontal=True, vertical_alignment="center", key="ciau-head"):
                    st.markdown(f'<div class="exp-sub">🕵 CIA UFO FILES · {len(cia):,} documents</div>', unsafe_allow_html=True)
                    st.button("🔄 More CIA files", key="ciau-more", type="tertiary",
                              on_click=lambda: ss.__setitem__("cia_ufo_page", ss.get("cia_ufo_page", 0) + 1))
                with st.container(horizontal=True, gap="small", key="ciau-rail"):
                    start = (cpage * 8) % len(corder)
                    for k in (corder + corder)[start:start + 8]:
                        x = cia[k]
                        with st.container(border=True, key=f"ciau-mini-{x['id'][-50:]}"):
                            st.markdown(f'<img class="ufo-th" src="https://archive.org/services/img/{html.escape(x["id"])}" alt="">'
                                        f'<div class="ufo-when">{x["year"] or "Undated"} · CIA document</div>'
                                        f'<div class="ufo-hook">{html.escape(x["title"][:110])}</div>', unsafe_allow_html=True)
                            st.button("Open the file", key=f"ciau-o-{x['id'][-50:]}", on_click=open_dossier, args=(x["id"],),
                                      type="tertiary")
        if view == "🏛 National Archives":
            if nu:
                npage = ss.get("nara_uap_page", 0)
                norder = sorted(range(len(nu)), key=lambda k: (not nu[k].get("image"), random.Random(seed + 4 + k).random()))
                with st.container(horizontal=True, vertical_alignment="center", key="nuap-head"):
                    st.markdown(f'<div class="exp-sub">🏛 NATIONAL ARCHIVES UAP COLLECTION · {len(nu):,} records</div>',
                                unsafe_allow_html=True)
                    st.button("🔄 More records", key="nuap-more", type="tertiary",
                              on_click=lambda: ss.__setitem__("nara_uap_page", ss.get("nara_uap_page", 0) + 1))
                with st.container(horizontal=True, gap="small", key="nuap-rail"):
                    start = (npage * 8) % len(norder)
                    for k in (norder + norder)[start:start + 8]:
                        x = nu[k]
                        with st.container(border=True, key=f"nuap-mini-{x['naId']}"):
                            img = (f'<img class="ufo-th" src="{html.escape(x["image"])}" alt="">' if x.get("image")
                                   else '<div class="ufo-th ufo-noth">🏛</div>')
                            st.markdown(img + f'<div class="ufo-when">{x["year"] or "Undated"} · National Archives</div>'
                                        f'<div class="ufo-hook">{html.escape(x["title"][:110])}</div>', unsafe_allow_html=True)
                            st.link_button("Open the record ↗", x["url"], type="tertiary")
        with st.form("ufo-form", border=False):
            uq = st.text_input("Search the UFO files", value=ss.get("ufo_q", ""), label_visibility="collapsed",
                               placeholder="Search the UFO files: orb, triangle, pilot, Utah…")
            if st.form_submit_button("🛸 Search the UFO files", width="stretch"):
                ss.ufo_q = uq.strip()
        q = ss.get("ufo_q", "")
        if q:
            rows = sources.search_ufo(recs, q)
            top = st.columns([4, 1], vertical_alignment="center")
            top[0].markdown(f'<div class="sect">UFO FILES · “{html.escape(q)}” · {len(rows)}</div>', unsafe_allow_html=True)
            top[1].button("✕ Clear", key="ufo-clear", on_click=lambda: ss.pop("ufo_q", None), type="tertiary")
            bbrows = sources.search_bluebook(bb, q) if bb else []
            words = [w for w in re.findall(r"[\w'-]+", q.lower()) if len(w) > 1]
            ciarows = [x for x in cia if words and all(w in (x["title"] + " " + x.get("desc", "") + " " + str(x["year"])).lower()
                                                       for w in words)][:30]
            nurows = [x for x in nu if words and all(w in (x["title"] + " " + x.get("snippet", "") + " " + str(x["year"])).lower()
                                                     for w in words)][:30]
            if nurows:
                st.markdown(f'<div class="exp-sub">🏛 NATIONAL ARCHIVES UAP COLLECTION · {len(nurows)} matching</div>',
                            unsafe_allow_html=True)
                for x in nurows[:15]:
                    st.markdown(f'<div class="fav-t"><b>🏛</b> <a href="{html.escape(x["url"])}" target="_blank">'
                                f'{html.escape(x["title"][:100])}</a><span>{x["year"] or "Undated"}</span></div>',
                                unsafe_allow_html=True)
            if ciarows:
                st.markdown(f'<div class="exp-sub">🕵 CIA UFO FILES · {len(ciarows)} matching</div>', unsafe_allow_html=True)
                for x in ciarows[:15]:
                    with st.container(horizontal=True, vertical_alignment="center", gap="small", key=f"ciau-row-{x['id'][-50:]}"):
                        st.markdown(f'<div class="fav-t"><b>🕵 CIA</b> {html.escape(x["title"][:90])}'
                                    f'<span>{x["year"] or "Undated"}</span></div>', unsafe_allow_html=True)
                        st.button("Open", key=f"ciau-ro-{x['id'][-50:]}", on_click=open_dossier, args=(x["id"],),
                                  type="tertiary")
            if not rows and not bbrows and not ciarows and not nurows:
                st.caption("Nothing matched. Try one simple word, like orb, disc, pilot or a state.")
            if bbrows:
                st.markdown(f'<div class="exp-sub">📁 PROJECT BLUE BOOK · {len(bbrows)}{"+" if len(bbrows) >= 60 else ""} '
                            f'case files matching the place or year</div>', unsafe_allow_html=True)
                for x in bbrows[:20]:
                    with st.container(horizontal=True, vertical_alignment="center", gap="small", key=f"bb-row-{x['id'][:60]}"):
                        st.markdown(f'<div class="fav-t"><b>📁 Case file</b> {html.escape(sources.bluebook_place(x))}'
                                    f'<span>{x["year"]} · U.S. Air Force</span></div>', unsafe_allow_html=True)
                        st.button("Open", key=f"bb-ro-{x['id'][:60]}", on_click=_bb_open, args=(x["id"],), type="tertiary")
                if rows:
                    st.markdown('<div class="exp-sub">🛸 PENTAGON 2026 RELEASE</div>', unsafe_allow_html=True)
            for r in rows[:30]:
                when = " · ".join(x for x in (r.get("incidentDate"), r.get("incidentLocation")) if x and x != "N/A")
                with st.container(horizontal=True, vertical_alignment="center", gap="small", key=f"ufo-row-{r['id']}"):
                    st.markdown((f'<img class="ufo-rth" src="{html.escape(_ufo_thumb(r))}" alt="">' if _ufo_thumb(r) else "")
                                + f'<div class="fav-t"><b>{html.escape(sources.ufo_kind(r))}</b> {html.escape(r["title"][:90])}'
                                f'<span>{html.escape(when or r["agency"])}</span></div>', unsafe_allow_html=True)
                    st.button("Open", key=f"ufo-ro-{r['id']}", on_click=_ufo_open, args=(r["id"],), type="tertiary")


# ── Today's Exhibit: one find a day ───────────────────────────────────────────────────────────────
def _exhibit_go(kind, ref):
    if kind == "ufo":
        ss.ufo_open = ref
        ss.scroll_to = ".st-key-ufo-box"
    elif kind == "nixon":
        ss.nixon_q = f"conv:{ref}"
        ss.scroll_to = ".st-key-nixon-box"


# ── Breaking: the latest war.gov UFO drop, as a front page of its own ─────────────────────────────────────────────
def _num(r):
    m = re.search(r"-UAP-[A-Z]*?(\d+)", r.get("title", ""))
    return int(m.group(1)) if m else -1


# One entry per war.gov release: what leads the page and how the files are grouped. A release without an entry still
# gets a page (newest files first, grouped by agency), so a new batch shows up on its own before it is curated.
RELEASES = {
    "2026-11-20": dict(
        n="eighth",
        banner="43 files, from Levelland to Kelly Johnson.",
        deck=("The Air Force's investigation of the famous Levelland sightings, a \"flying saucer\" reported by Lockheed's "
              "legendary engineer Kelly Johnson, two jet pilots chasing a radar target over Japan, the Harry Reid letters "
              "behind the Pentagon's secret advanced-aerospace program, and military video shot as recently as 2026."),
        top=["DOW-UAP-D191", "DOW-UAP-D206", "DOW-UAP-PR168", "DOW-UAP-D205", "DOW-UAP-D192"],
        groups=[
            ("✈", "The 1957 wave", "Air Force intelligence reports from the autumn the sky seemed full: Levelland, White Sands, a landed craft in Nebraska, and sightings from Japan to Peru.", lambda r: "Air Intelligence" in r["title"]),
            ("🏛", "The Harry Reid files", "How the Pentagon's secret advanced-aerospace program began: the DIA contract, the Bigelow Aerospace report and the senator's letters, 2008–2010.", lambda r: any(k in r["title"] for k in ("AAWSAP", "AATIP", "BAASS", "Reid"))),
            ("🕵", "CIA, 1952: the saucer summer", "The CIA scrambles after a wave of reports and a White House question, and its director wonders about psychological warfare.", lambda r: r["agency"] == "CIA"),
            ("📁", "California cold cases, 1949–1966", "Project Blue Book records, including the sighting by Lockheed's Kelly Johnson.", lambda r: "Unresolved UAP Report" in r["title"]),
            ("🎥", "New military video", "Infrared and camera footage from U.S. Central Command, 2020–2026.", lambda r: r.get("type") == "VID"),
            ("📡", "A 2023 radar mystery", "Eight radar hits that may have been one very fast object.", lambda r: "Radar" in r["title"]),
        ]),
    "2026-12-11": dict(
        n="ninth",
        banner="81 files, from the 1952 Washington, D.C. sightings to FAA pilot reports.",
        deck=("The summer of 1952, when unknown targets on radar over Washington, D.C. led to the Air Force's largest press "
              "conference since World War II, with audio, Project Blue Book case files and Air Force intelligence reports. "
              "Plus a 2026 memo from the Pentagon's UFO office, Navy aviation hazard reports over the Atlantic, FAA "
              "pilot reports from 2015 to 2024, and two files from the George W. Bush Library."),
        top=[lambda r: r.get("type") == "AUD", lambda r: "Samford" in r["title"] or "Press Conference" in r["title"],
             "DOW-UAP-D276", lambda r: ufo_code(r).startswith("FAA"), lambda r: 268 <= _num(r) <= 275],
        groups=[
            ("🏛", "Washington, D.C., summer 1952", "Radar at the capital's airports tracked unknown targets on back-to-back weekends in July 1952, and the Air Force called a Pentagon press conference to explain. Audio, the press-conference transcript, case files and intelligence reports.", lambda r: ufo_year(r) == "1952" or r.get("type") == "AUD"),
            ("✈", "Navy aviation hazard reports, 2013–2019", "Navy aircrews report hazards over the Atlantic Ocean.", lambda r: ufo_code(r).startswith("DOW") and 268 <= _num(r) <= 275),
            ("🛩", "FAA SkyWatch reports, 2015–2024", "Sightings logged with the Federal Aviation Administration, from the Atlantic to Washington, Virginia, Vermont, Arizona, California and Florida.", lambda r: ufo_code(r).startswith("FAA")),
            ("📄", "The Pentagon UFO office's 2026 memo", "AARO's memorandum on a 2005 \"smoke object\" at a national security site.", lambda r: ufo_code(r) == "DOW-UAP-D276"),
            ("🇺🇸", "From the George W. Bush Library", "Two files held by the National Archives.", lambda r: "Archives" in r["agency"] or "NARA" in r["agency"]),
        ]),
}


def _rel_iso(d):
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{2,4})$", str(d or "").strip())
    if not m:
        return ""
    y = int(m.group(3))
    return f"{y + 2000 if y < 100 else y:04d}-{int(m.group(1)):02d}-{int(m.group(2)):02d}"


def latest_release():
    """ISO date of the newest war.gov release in the data (e.g. '2026-12-11')."""
    ds = [_rel_iso(r.get("releaseDate")) for r in ufo_records(APP_CODE_VERSION)]
    ds = [d for d in ds if d]
    return max(ds) if ds else ""


def release_conf(iso):
    conf = dict(RELEASES.get(iso, {}))
    conf.setdefault("n", "latest")
    conf.setdefault("top", [])
    conf.setdefault("groups", [])
    return conf


def ufo_code(r):
    m = re.match(r"([A-Z]{2,4}-UAP-[A-Z]*\d+)", r.get("title", ""))
    return m.group(1) if m else ""


def ufo_hook(r):
    return UFO_HOOKS.get(r["id"]) or UFO_CODE_HOOKS.get(ufo_code(r))


def ufo_year(r):
    """The year from the official title ("..., Texas, 1957"); the date fields vary in format."""
    m = re.findall(r"(?:19|20)\d\d", r.get("title", ""))
    return m[-1] if m else ""


@st.cache_data(show_spinner=False)
def ufo_extra_by_code(v=APP_CODE_VERSION):
    """Our own copies of the latest release: short plain-English summaries and reliable page thumbnails."""
    import json
    try:
        with open(os.path.join(os.path.dirname(__file__), "data", "ufo_extra.json")) as f:
            return {x["code"]: x for x in json.load(f)}
    except Exception:
        return {}


def breaking_records():
    iso = latest_release()
    recs = [r for r in ufo_records(APP_CODE_VERSION) if _rel_iso(r.get("releaseDate")) == iso]
    order = {c: i for i, c in enumerate(UFO_NEW_FEATURED)}
    return sorted(recs, key=lambda r: (order.get(ufo_code(r), 999), 0 if ufo_hook(r) else 1, r["title"]))


def _brk_set(k):
    ss.brk_read = None if ss.get("brk_read") == k else k


def _brk_item(r, key, big=False):
    hook = ufo_hook(r) or r["title"]
    when = " · ".join(x for x in (ufo_year(r), r.get("incidentLocation")) if x and x != "N/A")
    mine = ufo_extra_by_code(APP_CODE_VERSION).get(ufo_code(r), {})
    thumb = mine.get("thumbnailUrl") or _ufo_thumb(r) or _ufo_visual(r)
    summary = mine.get("description") or r["description"]
    link = r.get("fileUrl") or (f'https://www.dvidshub.net/video/{r["dvidsVideoId"]}' if r.get("dvidsVideoId") else "#")
    st.markdown(f'<div class="brk-item{" big" if big else ""}">'
                f'<a href="{html.escape(link)}" target="_blank" class="brk-thumb">'
                f'<img src="{html.escape(thumb)}" alt=""><span class="brk-new">{"▶ VIDEO" if r.get("dvidsVideoId") else "NEW"}</span></a>'
                f'<div class="brk-body"><div class="brk-when">{html.escape(r["agency"])} · {html.escape(when)}</div>'
                f'<div class="brk-hook">{html.escape(hook)}</div>'
                f'<div class="brk-sum">{html.escape(summary)}</div>'
                f'<div class="brk-code">{html.escape(r["title"])}</div></div></div>', unsafe_allow_html=True)
    with st.container(horizontal=True, gap="small", key=f"brk-act-{key}"):
        reading = ss.get("brk_read") == key
        vid = bool(r.get("dvidsVideoId"))
        st.button(("✕ Close" if reading else "▶ Watch it here") if vid else ("✕ Close the text" if reading else "📄 Read it here"),
                  key=f"brk-r-{key}", on_click=_brk_set, args=(key,), type="secondary" if reading else "primary")
        if not vid:
            st.link_button("Original scan ↗", link)
        fav_button({"url": link, "title": r["title"], "source": "UFO Files",
                    "date": str(r.get("incidentDate") or "")[:4], "kind": "UFO file"}, f"brk-f-{key}")
    if ss.get("brk_read") == key:
        st.markdown(f'<div class="brk-full"><b>The government’s description:</b> {html.escape(r["description"])}</div>',
                    unsafe_allow_html=True)
    if ss.get("brk_read") == key and r.get("dvidsVideoId"):
        st.iframe(f'https://www.dvidshub.net/video/embed/{r["dvidsVideoId"]}', height=260)
        st.caption("Government video via DVIDS. The time-coded description is the government's own and is not an analytical conclusion.")
    elif ss.get("brk_read") == key:
        with st.spinner("Opening the file…"):
            txt = cached_ufo_text(r["id"], APP_CODE_VERSION)
        st.caption("Machine-read from the government's scan, so expect some garbled words. The original is one tap away.")
        st.markdown('<div class="ufo-report">' + html.escape(txt[:30000]).replace("\n", "<br>") + "</div>",
                    unsafe_allow_html=True)


def breaking_tab():
    recs = breaking_records()
    if not recs:
        st.info("No recent batch to show. Check the UFO Files on the Search tab.")
        return
    iso = latest_release()
    conf = release_conf(iso)
    from datetime import date
    nice = date.fromisoformat(iso).strftime("%B %-d, %Y").upper() if iso else ""
    by_code = {ufo_code(r): r for r in recs}
    years = sorted(int(ufo_year(r)) for r in recs if ufo_year(r))
    agencies = sorted({r["agency"] for r in recs if r.get("agency")})
    media = sum(1 for r in recs if r.get("type") in ("VID", "AUD", "IMG"))
    stats = (f'<div><b>{len(recs)}</b><span>new files</span></div>'
             + (f'<div><b>{years[0]}–{years[-1]}</b><span>years covered</span></div>' if years else "")
             + f'<div><b>{len(agencies)}</b><span>agenc{"y" if len(agencies) == 1 else "ies"}</span></div>'
             + (f'<div><b>{media}</b><span>audio, video & images</span></div>' if media else ""))
    deck = conf.get("deck") or (f"{len(recs)} newly released files from " + ", ".join(agencies) + ".")
    st.markdown(
        f'<div class="brk-hero"><div class="brk-live"><span class="dot"></span>MOST RECENT BATCH · RELEASED {nice}</div>'
        f'<div class="brk-h1">The Pentagon’s most recent batch of UFO files</div>'
        f'<div class="brk-deck">The {html.escape(conf["n"])} release from war.gov/UFO: {html.escape(deck)}</div>'
        f'<div class="brk-stats">{stats}</div></div>', unsafe_allow_html=True)
    # the lead stories: the release's own picks, else the files with headlines, else audio/video first
    top, used = [], set()
    for t in conf["top"]:
        r = by_code.get(t) if isinstance(t, str) else next((x for x in recs if x["id"] not in used and t(x)), None)
        if r and r["id"] not in used:
            top.append(r)
            used.add(r["id"])
    for r in sorted(recs, key=lambda x: (0 if ufo_hook(x) else 1, 0 if x.get("type") in ("AUD", "VID") else 1)):
        if len(top) >= 5:
            break
        if r["id"] not in used:
            top.append(r)
            used.add(r["id"])
    st.markdown('<div class="brk-sec">🔥 THE BIG FIVE</div>', unsafe_allow_html=True)
    for n, r in enumerate(top[:5], 1):
        st.markdown(f'<div class="brk-num">{n:02d}</div>', unsafe_allow_html=True)
        _brk_item(r, f"top{n}", big=True)
    st.markdown(f'<div class="brk-sec">🗂 EVERYTHING IN THE DROP · {len(recs)} FILES</div>', unsafe_allow_html=True)
    groups = list(conf["groups"]) or [("🏛", a, "", (lambda r, a=a: r.get("agency") == a)) for a in agencies]
    shown = set()
    for icon, name, blurb, test in groups:
        items = [r for r in recs if test(r) and r["id"] not in shown]
        if not items:
            continue
        shown.update(r["id"] for r in items)
        with st.expander(f"{icon}  {name} · {len(items)}"):
            if blurb:
                st.markdown(f'<div class="intro">{html.escape(blurb)}</div>', unsafe_allow_html=True)
            for r in items[:60]:
                _brk_item(r, f"g{r['id']}")
    rest = [r for r in recs if r["id"] not in shown]
    if rest:
        with st.expander(f"📎  Other files · {len(rest)}"):
            for r in rest[:60]:
                _brk_item(r, f"o{r['id']}")
    st.caption(f"Source: Department of War, war.gov/UFO, release of {nice.title()}. Headlines and summaries marked as "
               "Archive Hunter's are written from each file's own text; otherwise the description is the government's. "
               "Witness accounts are what was reported, not verified findings.")


def _go_breaking():
    ss.main_tabs = TAB_BREAKING


@st.cache_data(ttl=1800, show_spinner=False)
def latest_news(v=APP_CODE_VERSION):
    """Recent headlines about secret records (data/news.json, rebuilt every 6 hours by GitHub Actions). On a server
    that stays up for weeks the file on disk goes stale, so read the newest copy from GitHub first."""
    import json
    try:
        r = sources.requests.get("https://raw.githubusercontent.com/michaelgcorn-sys/Archivehunter/main/data/news.json",
                                 timeout=8)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    try:
        with open(os.path.join(os.path.dirname(__file__), "data", "news.json")) as f:
            return json.load(f)
    except Exception:
        return {}


def news_box():
    items = (latest_news(APP_CODE_VERSION) or {}).get("items") or []
    if not items:
        return
    rows = "".join(
        f'<a class="nw-row" href="{html.escape(x["url"])}" target="_blank" rel="noopener">'
        f'<span class="nw-t">{html.escape(x["title"])}</span>'
        f'<span class="nw-m">{html.escape(x.get("outlet") or "")} · {html.escape(x.get("date") or "")}</span></a>'
        for x in items[:5])
    st.markdown(f'<div class="nw-box"><div class="nw-k">📰 LATEST DECLASSIFIED NEWS</div>{rows}'
                '<div class="nw-foot">Headlines from the past week about secret records, updated every few hours. '
                'Links open the news outlet.</div></div>', unsafe_allow_html=True)


def todays_exhibit():
    from datetime import datetime
    from zoneinfo import ZoneInfo
    today = datetime.now(ZoneInfo("America/New_York")).date()
    curated_ids = {e[1] for e in EXHIBITS if e[0] == "ufo"} | {i for i, _l, _h in UFO_EYEWITNESS}
    extra = []
    for i, label, hook in UFO_EYEWITNESS:                    # the hand-written eyewitness picks
        if i not in {e[1] for e in EXHIBITS}:
            extra.append(("ufo", i, "🛸 THE UFO FILES", hook, label))
    for i in ufo_account_pool(APP_CODE_VERSION):             # then every other account with a plain-English headline
        if i not in curated_ids and i in UFO_HOOKS:
            r = ufo_by_id(i)
            if r:
                extra.append(("ufo", i, "🛸 THE UFO FILES", UFO_HOOKS[i], f'{r["agency"]} · {_account_label(r)}'))
    for i, hook in UFO_VISUAL_HOOKS.items():                  # picture-led stories: the videos, photos and drawings
        r = ufo_by_id(i)
        if r and i not in curated_ids:
            extra.append(("ufo", i, "🛸 THE UFO FILES", hook, f'{r["agency"]} · {_account_label(r)}'))
    allx = [e for e in list(EXHIBITS) + extra if e[0] == "ufo" and ufo_picture(e[1], APP_CODE_VERSION)[0]] or list(EXHIBITS)
    random.Random(7).shuffle(allx)              # mix story types day to day instead of running through one list
    # one entry per case: the five agents' statements about the same 2023 event shouldn't take five days of the rotation
    seen_pic, seen_case, uniq = set(), set(), []
    for e in allx:
        r = ufo_by_id(e[1]) if e[0] == "ufo" else None
        pic = ufo_picture(e[1], APP_CODE_VERSION)[0] if r else ""
        m = re.search(r"(19|20)\d\d", str((r or {}).get("incidentDate") or ""))
        case = (re.sub(r"\W+", " ", str((r or {}).get("incidentLocation") or "")).lower().replace("westen", "western").strip(),
                m.group() if m else "") if r else None
        if (pic and pic in seen_pic) or (case and case[0] and case in seen_case):
            continue
        seen_pic.add(pic)
        seen_case.add(case)
        uniq.append(e)
    allx = uniq or allx
    kind, ref, kicker, headline, source = allx[today.toordinal() % len(allx)]
    img, official, prov, img_tag = "", "", "", ""
    if kind == "ufo":
        r = ufo_by_id(ref)
        if not r:
            return
        official = r["title"]
        prov = ufo_provenance(r)
        img, xp = ufo_picture(ref, APP_CODE_VERSION)    # a real picture of the case, never a typed page
        if img and xp != prov:
            img_tag = "🎨 Illustration" if xp.startswith("🎨") else xp.split(" · ")[0]
        elif img and xp.startswith("🎨"):
            img_tag = "🎨 Illustration"
        if not img:
            img = _ufo_thumb(r)
    elif kind == "nixon":
        t = hjc_transcripts(APP_CODE_VERSION).get(ref)
        official = (t or {}).get("label", "")
        prov = "🎧 White House tape, with the 1974 House Judiciary transcript"
    with st.container(border=True, key="exhibit"):
        st.markdown(f'<div class="ex-hero" style="background-image:url(\'{html.escape(img)}\')">'
                    f'<span class="ex-stamp">DECLASSIFIED</span>'
                    + (f'<span class="img-tag ex-tag">{html.escape(img_tag)}</span>' if img_tag else "")
                    + f'<div class="ex-over"><div class="ex-k">⭐ TODAY’S EXHIBIT · {today.strftime("%b %-d").upper()}</div>'
                    f'<div class="ex-h">{html.escape(headline)}</div><div class="ex-src">{html.escape(source)}</div></div></div>'
                    + (f'<div class="prov">{html.escape(prov)}</div>' if prov else "")
                    + (f'<div class="ex-official">Official title: {html.escape(official)}</div>' if official else ""),
                    unsafe_allow_html=True)
        st.button("Open today's exhibit →", key="exhibit-go", on_click=_exhibit_go, args=(kind, ref), type="primary",
                  width="stretch")

share_site_button("share-top")      # top of the page: the phone's share sheet, or copy the link
tab_search, tab_breaking, tab_explore, tab_ancient, tab_corp = st.tabs(
    [TAB_SEARCH, TAB_BREAKING, TAB_EXPLORE, TAB_ANCIENT, TAB_CORP], key="main_tabs", on_change="rerun")
with tab_breaking:
    breaking_tab()

with tab_search:
    # ── Search box ───────────────────────────────────────────────────────────────
    QUICK = ["MKUltra", "JFK Oswald Mexico City", "Roswell", "Epstein", "Area 51", "Stargate",
             "COINTELPRO", "Bay of Pigs", "Operation Northwoods"]

    def _use_quick():
        """A quick button fills the search box and runs it, then un-highlights itself."""
        if ss.get("quick"):
            ss.qbox = ss.quick
            ss.run_quick = True
        ss.quick = None


    def _go_home():
        """Clear the search and bring back the front page (tiles and all)."""
        for k in ("results", "status"):
            ss[k] = [] if k == "results" else {}
        ss.query, ss.qbox, ss.open_doc, ss.ocr_doc = "", "", None, None
        ss.main_tabs = TAB_SEARCH

    ss.setdefault("qbox", "")
    if not ss.get("status"):
        _conf = release_conf(latest_release())
        _line = _conf.get("banner") or f"{len(breaking_records())} new files."
        st.markdown('<div class="brk-banner"><span class="dot"></span><b>MOST RECENT BATCH</b>'
                    f'<span>The Pentagon’s latest UFO release: {html.escape(_line)}</span></div>', unsafe_allow_html=True)
        st.button("🆕 See the most recent batch →", key="brk-go", on_click=_go_breaking, type="tertiary")
    _sw = st.container(key="searchwrap")
    with _sw, st.form("search", border=False):
        st.markdown(f'<div class="q-label">🔎 SEARCH CIA, FBI, NSA + {len(ALL) - 3} MORE ARCHIVES</div>', unsafe_allow_html=True)
        ex = ss.setdefault("q_example", random.choice(["Operation Northwoods", "MKUltra", "Area 51", "Roswell", "Gulf of Tonkin",
                                                       "Bay of Pigs", "Lee Harvey Oswald", "Project Stargate"]))
        st.text_input("Search", key="qbox", placeholder=f'Try "{ex}"', label_visibility="collapsed")
        go = st.form_submit_button("Search millions of declassified files", type="primary", width="stretch")

    q = ss.qbox
    if ss.pop("run_quick", False):
        go = True
    ss.setdefault("chosen", ALL)
    ss.chosen = [c for c in ss.chosen if c in ALL] or ALL      # drop archives that were removed
    chosen = ss.chosen
    home = not (go and q.strip()) and not ss.get("status")     # results go straight under the search bar

    def _archive_picker():
        st.markdown(f'<div class="which">Searching {len(ss.chosen)} archives at once · CIA, FBI, NSA, State Dept and more</div>',
                    unsafe_allow_html=True)
        with st.expander("See or change which archives"):
            picked = st.pills("Archives", ALL, selection_mode="multi", default=ss.chosen, label_visibility="collapsed")
            if picked is not None and list(picked) != list(ss.chosen):
                ss.chosen = list(picked)
                st.rerun()

    def _popular(label):
        with st.container(key="popular"):
            st.markdown(f'<div class="pop-label">{label}</div>', unsafe_allow_html=True)
            st.pills("Try", QUICK, key="quick", on_change=_use_quick, label_visibility="collapsed")

    if home and WIDE:                   # desktop: big exhibit on the left, the day's extras alongside
        left, right = st.columns([7, 5], gap="large")
        with left:
            if not st.query_params.get("doc"):
                todays_exhibit()
        with right:
            _popular("🔥 Popular searches")
            news_box()
            on_this_day_card()
            _archive_picker()
            saved_files()
    elif home:
        _popular("🔥 Popular · swipe →")
        if not st.query_params.get("doc"):
            todays_exhibit()
        news_box()
        _archive_picker()
        saved_files()

    if go and q.strip():
        ss.query = sources.normalize_query(q)
        ss.open_doc = None
        with st.spinner(f"Searching {len(chosen)} archives at once…"):
            ss.results, ss.status = cached_search(ss.query, tuple(chosen), APP_CODE_VERSION)

    # ── Deep dives: tiles on the empty front page ──────────────────────────────
    if not ss.status:
        if not WIDE:
            on_this_day_card()
        ufo_box()
        with st.spinner("Pulling Top Secret documents from the archives…"):
            top_secret_strip()
        if WIDE:
            a, b = st.columns(2, gap="large")
            with a:
                nixon_box()
            with b:
                nara_box()
        else:
            nixon_box()
            nara_box()
        st.markdown('<div class="sect">DEEP DIVES · tap a topic</div>', unsafe_allow_html=True)
        topic_tiles("home", with_ancient=True)

    # ── Results ──────────────────────────────────────────────────────────────────
    results, status = ss.results, ss.status
    st.markdown('<div id="results-anchor"></div>', unsafe_allow_html=True)
    if status:
        show_trail("res")
        if ss.pop("scroll_results", False):
            _scroll("#results-anchor")
        st.button("🏠  Back to home", key="home-top", on_click=_go_home, width="stretch")
        ok = [f"{n} {c}" for n, c in status.items() if isinstance(c, int)]
        bad = [n for n, c in status.items() if not isinstance(c, int)]
        st.caption(f"**{len(results)} results** for “{ss.query}” · " + " · ".join(ok)
                   + (f"  \n⚠️ No answer from: {', '.join(bad)}" if bad else ""))

        explainer = explainers.find_program(ss.query) or explainers.find_event(ss.query)
        if WIDE:
            col_list, col_read = st.columns([5, 6], gap="large")
        else:
            col_list, col_read = st.container(), None
        with col_list:
            if not WIDE:
                explainer_card(explainer, "res")
            have = sorted({r["source"] for r in results})
            only = st.pills("Show", ["All"] + have, default="All", label_visibility="collapsed") or "All"
            shown = [r for r in results if only == "All" or r["source"] == only]
            shown = when_where(shown, ss.query)

            if not shown:
                st.info("Nothing came back. Try fewer or different words, or one of the browser links below.")

            for i, r in enumerate(shown[:80]):
                render_result(r, f"r{i}", inline=not WIDE)
        if col_read is not None:
            with col_read, st.container(key="reader"):
                opened = next(((i, r) for i, r in enumerate(shown[:80]) if r["url"] == ss.open_doc), None)
                if opened:
                    i, r = opened
                    st.markdown(f'<div class="reader-k">📖 READING · {html.escape(r["source"])}</div>'
                                f'<div class="reader-t">{html.escape(r["title"])}</div>', unsafe_allow_html=True)
                    render_passages(r, f"rd{i}", ss.query)
                    st.button("✕ Close", key="reader-close", on_click=lambda: ss.update(open_doc=None), type="tertiary")
                else:
                    if explainer:
                        explainer_card(explainer, "res")
                    st.markdown('<div class="reader-k">📖 READING PANE</div>'
                                '<div class="intro">Tap <b>🔎 Find my words inside</b> on any result and the passages that '
                                'mention your search open here, next to the list.</div>', unsafe_allow_html=True)
        st.button("🏠  Back to home", key="home-bottom", on_click=_go_home, width="stretch")

    # ── Sites that only work in the browser ──────────────────────────────────────
    st.divider()
    term = urllib.parse.quote(ss.query or "")
    if term:
        st.markdown(f"**Not in the main search** · these archives only work on their own websites. "
                    f"Tap one to open it with “{html.escape(ss.query)}” filled in (opens in a new tab).")
    else:
        st.markdown("**Not in the main search** · these archives only work on their own websites. "
                    "Tap one to visit it (opens in a new tab). Search first and they open with your words filled in.")
    c = st.columns(2)
    links = [b for b in BROWSER_ONLY if not (b[0].startswith("National Archives") and sources.NARA_ON)]
    for j, (name, tpl, home) in enumerate(links):
        c[j % 2].link_button(name, tpl.replace("{q}", term) if term else home, width="stretch")
    st.caption("🌐 **Site not in English?** iPhone Safari: tap **aA** in the address bar, then **Translate to English**. "
               "Chrome: tap the translate icon in the address bar.")


# ── Explore: browse by topic ──────────────────────────────────────────────────
with tab_explore:
    st.markdown('<div class="intro">Not sure what to search for? Pick a topic. You get hand-picked '
                'documents (checked against the source) plus fresh finds from the CIA files.</div>',
                unsafe_allow_html=True)
    fresh_releases()
    topic_tiles("ex")
    topic = ss.topic if ss.topic in TOPIC_LABELS else TOPIC_LABELS[0]
    if topic:
        name, icon, cia_q, main_q, pick_ids = CATEGORIES[TOPIC_LABELS.index(topic)]
        st.markdown(f'<div class="topic-head">{html.escape(icon)} {html.escape(name)}</div>'
                    f'<div class="intro">{html.escape(TEASERS[name])}</div>', unsafe_allow_html=True)
        if name == "Presidential Daily Briefs":
            pdb_block()
        else:
            picks = [PICKS[p] for p in pick_ids]
            if picks:
                st.markdown('<div class="sect">★ EDITOR\'S PICKS</div>', unsafe_allow_html=True)
                for i, r in enumerate(picks):
                    render_result(r, f"ep{i}", query=main_q)
            st.markdown(f'<div class="sect">FROM THE CIA FILES · “{html.escape(cia_q)}”</div>', unsafe_allow_html=True)
            try:
                live = cached_cia(cia_q, APP_CODE_VERSION)
            except Exception:
                live = []
                st.caption("The CIA files didn't answer just now. Try again in a minute.")
            for i, r in enumerate(live):
                render_result(r, f"ec{i}", query=main_q)
            if st.button(f"Search all {len(ALL)} archives for “{main_q}”", key=f"exall{name}", width="stretch"):
                ss.explore_all = main_q
            if ss.get("explore_all") == main_q:
                with st.spinner("Searching every archive…"):
                    more, _ = cached_search(main_q, tuple(ALL), APP_CODE_VERSION)
                seen = {r["url"] for r in picks + live}
                more = [r for r in more if r["url"] not in seen]
                st.markdown(f'<div class="sect">MORE FROM ALL ARCHIVES · {len(more)}</div>', unsafe_allow_html=True)
                for i, r in enumerate(more[:40]):
                    render_result(r, f"ea{i}", query=main_q)

# ── Ancient Intelligence: spies and secret reports from the ancient world ─────
with tab_ancient:
    st.markdown('<div class="anc-intro"><b>Long before the CIA</b>, kings ran spies, read intelligence '
                'reports, put plotters on trial and investigated corruption, on clay, papyrus, wood and lead. '
                'These are real ones, and every quote comes from the scholars who published them. The originals are '
                'in ancient scripts (cuneiform, hieratic, Latin cursive) that no translation app can read, so the '
                'source pages often show only the original or catalog details.</div>', unsafe_allow_html=True)
    for i, item in enumerate(ANCIENT):
        img = None
        if item["met_id"]:
            try:
                img = cached_met_image(item["met_id"], APP_CODE_VERSION)
            except Exception:
                img = None
        quote = (f'<div class="anc-quote">“{html.escape(item["quote"])}”</div>' if item["quote"] else "")
        pic = (f'<img class="anc-img" src="{html.escape(img)}" alt="{html.escape(item["title"])}">' if img else "")
        st.markdown(
            f'<div class="anc-card">{pic}<div class="anc-where">{html.escape(item["where"])}</div>'
            f'<div class="anc-title">{html.escape(item["title"])}</div>'
            f'<div class="anc-what">{html.escape(item["what"])}</div>{quote}'
            + (f'<div class="anc-lang">Original: {html.escape(item["lang"])}'
               f'{" · English translation by the scholars who published it" if item["quote"] else ""}</div>'
               if item.get("lang") else "") +
            f'<a class="anc-src" href="{html.escape(item["url"])}" target="_blank">{html.escape(item["source"])} ↗</a></div>',
            unsafe_allow_html=True)
    if st.button("🏺 Show more ancient tablets from the Met Museum", key="metmore", width="stretch"):
        ss.met_more = True
    if ss.get("met_more"):
        with st.spinner("Pulling tablets from the Metropolitan Museum…"):
            try:
                gallery = cached_met_gallery(APP_CODE_VERSION)
            except Exception:
                gallery = []
        if gallery:
            tiles = "".join(
                f'<a class="met-tile" href="{html.escape(g["url"])}" target="_blank">'
                f'<img src="{html.escape(g["img"])}" alt=""><span>{html.escape(g["title"])}'
                f'{" · " + html.escape(g["date"]) if g["date"] else ""}</span></a>' for g in gallery)
            st.markdown(f'<div class="met-grid">{tiles}</div>', unsafe_allow_html=True)
            st.caption("Photos: The Metropolitan Museum of Art, public domain.")
        else:
            st.caption("The Met didn't answer just now. Try again in a minute.")


# ── Corporate Secrets: company records pried loose by lawsuits, leaks and investigations ──
def _corp_go(q):
    ss.corp_q = q


with tab_corp:
    st.markdown('<div class="intro"><b>Not every secret is the government\'s.</b> These are companies\' own '
                'internal memos, emails and research, made public through lawsuits, leaks and investigations. '
                'Kept separate from the main search, which sticks to government records.</div>',
                unsafe_allow_html=True)
    with st.form("corpform", border=False):
        cq = st.text_input("Search company documents", value=ss.get("corp_q", ""), label_visibility="collapsed",
                           placeholder="Company, product or chemical, e.g. Marlboro, OxyContin, PFOA")
        if st.form_submit_button("Search company documents", type="primary", width="stretch"):
            ss.corp_q = sources.normalize_query(cq)
    if ss.get("corp_q"):
        q = ss.corp_q
        with st.spinner("Searching the industry documents archive…"):
            try:
                corp_res = cached_corp(q, APP_CODE_VERSION)
            except Exception:
                corp_res = None
        if corp_res is None:
            st.caption("The industry documents archive didn't answer just now. Try again in a minute.")
        else:
            st.markdown(f'<div class="sect">INDUSTRY DOCUMENTS · “{html.escape(q)}” · {len(corp_res)}</div>',
                        unsafe_allow_html=True)
            if not corp_res:
                st.caption("Nothing came back. Try one distinctive word, or open the archive directly below.")
            for i, r in enumerate(corp_res):
                render_result(r, f"co{i}", query=q)
        st.link_button(f"More from the UCSF archive on Google: “{q}”",
                       "https://www.google.com/search?q=" + urllib.parse.quote(f"site:industrydocuments.ucsf.edu {q}"),
                       width="stretch")
    st.markdown('<div class="sect">THE BIG CORPORATE FILES</div>', unsafe_allow_html=True)
    for i, c in enumerate(CORPORATE):
        st.markdown(
            f'<div class="corp-card"><div class="corp-title">{html.escape(c["icon"])} {html.escape(c["title"])}</div>'
            f'<div class="corp-what">{html.escape(c["what"])}</div>'
            f'<a class="corp-src" href="{html.escape(c["url"])}" target="_blank">{html.escape(c["source"])} ↗</a></div>',
            unsafe_allow_html=True)
        if c["search"]:
            st.button(f"🔎 Search these files: “{c['search']}”", key=f"corpgo{i}", on_click=_corp_go,
                      args=(c["search"],), type="tertiary")

# ── Self-test ────────────────────────────────────────────────────────────────
with st.expander("Check which archives are working"):
    if st.button("Run check", width="stretch"):
        from concurrent.futures import ThreadPoolExecutor
        def one(n):
            try:
                got = SOURCES[n](TEST_QUERIES[n])
                how = f" · {got[0]['kind']}" if n == "CIA" and got else ""
                return n, f"✅ {len(got)} results{how}"
            except Exception as e:
                return n, f"❌ {type(e).__name__}: {str(e)[:80]}"
        with st.spinner("Testing each archive…"), ThreadPoolExecutor(10) as ex:
            for n, msg in ex.map(one, ALL):
                st.write(f"**{n}** — {msg}")
        with st.spinner("Checking the CIA…"):
            st.caption("**CIA details:**  \n" + "  \n".join(diagnose_cia()))
        with st.spinner("Checking the National Archives…"):
            if not sources.NARA_ON:
                st.write("**National Archives (own box)** — ⚠️ no key found in Secrets")
            else:
                try:
                    st.write(f"**National Archives (own box)** — ✅ {len(sources.search_nara('Oswald', 5))} results")
                except Exception as e:
                    st.write(f"**National Archives (own box)** — ❌ {type(e).__name__}: {str(e)[:80]}")
        with st.spinner("Checking Corporate Secrets…"):
            try:
                direct = len(sources._ucsf_api("nicotine", 5))
                st.write(f"**Corporate Secrets (UCSF)** — direct line: ✅ {direct} results")
            except Exception as e:
                try:
                    st.write(f"**Corporate Secrets (UCSF)** — direct line ❌ {type(e).__name__}; "
                             f"web-search backup: {len(search_ucsf('nicotine', 5))} results")
                except Exception as e2:
                    st.write(f"**Corporate Secrets (UCSF)** — ❌ {type(e2).__name__}")

# ── Before / After: redactions removed (trial section) ─────────────────────────
@st.cache_data(ttl=30 * 24 * 3600, show_spinner=False, max_entries=10)
def cached_reveal(key, v=APP_CODE_VERSION):
    case = next(c for c in redactions.CASES if c["key"] == key)
    return redactions.find_reveal(case)


st.divider()
st.markdown('<div class="ba-head">⬛ BEFORE / AFTER</div>'
            '<div class="intro">The same secret document, released twice: first with black boxes, then again in '
            'March 2025 with them lifted. Tap the page to see what the censors hid. Both versions are official public releases.</div>', unsafe_allow_html=True)
labels = {c["short"]: c for c in redactions.CASES}
pick = st.pills("Document", list(labels), default=list(labels)[0], key="ba-pick", label_visibility="collapsed")
case = labels.get(pick) or redactions.CASES[0]
st.markdown(f'<div class="dos-title">{html.escape(case["title"])}</div>'
            f'<div class="meta">{html.escape(case["when"])} · JFK record {html.escape(case["record"])}</div>',
            unsafe_allow_html=True)
with st.spinner("Pulling both versions from the National Archives…"):
    try:
        rv = cached_reveal(case["key"], APP_CODE_VERSION)
    except Exception:
        rv = None
if not rv:
    st.caption("Couldn't load both versions from the National Archives just now. Try again in a minute.")
else:
    revealed = st.session_state.get(f"ba-show-{case['key']}", False)
    label = "🔒 Tap to declassify" if not revealed else "↩ Show the censored version"
    if st.button(label, key=f"ba-btn-{case['key']}", type="primary" if not revealed else "secondary", width="stretch"):
        st.session_state[f"ba-show-{case['key']}"] = not revealed
        st.rerun()
    tag = ("DECLASSIFIED · March 2025 release" if revealed else "CENSORED · earlier release")
    st.markdown(f'<div class="ba-tag {"open" if revealed else "shut"}">{tag} · page {rv["page"]} of {rv["pages"]}</div>',
                unsafe_allow_html=True)
    st.image(rv["after"] if revealed else rv["before"], width="stretch")
    if rv["drop"] < 0.002:
        st.caption("The two versions of this page look nearly identical; the changes may be small, like a few names.")
    st.markdown(f'<div class="ba-sub">WHAT IT IS</div><div class="ba-text">{html.escape(case["what"])}</div>'
                f'<div class="ba-sub">WHY IT WAS SECRET</div><div class="ba-text">{html.escape(case["why"])}</div>'
                f'<div class="links"><a href="{html.escape(rv["old"])}" target="_blank">📄 Censored version ↗</a> '
                f'<a href="{html.escape(rv["new"])}" target="_blank">📄 2025 version ↗</a> '
                f'<a href="{redactions.NSA_POST}" target="_blank">National Security Archive analysis ↗</a></div>',
                unsafe_allow_html=True)

# ── Time Machine: the Wayback Machine as a fun link ───────────────────────────
st.divider()
st.markdown('<div class="ts-head"><b>🕰 TIME MACHINE</b><span>see government websites as they looked years ago, '
            'saved by the Wayback Machine</span></div>', unsafe_allow_html=True)
TRIPS = [
    ("CIA.gov in 1997", "https://web.archive.org/web/1997/https://www.cia.gov/"),
    ("FBI.gov in 2001", "https://web.archive.org/web/2001/https://www.fbi.gov/"),
    ("FBI Vault at launch, 2011", "https://web.archive.org/web/2011/https://vault.fbi.gov/"),
    ("NSA.gov in 2013, the Snowden year", "https://web.archive.org/web/2013/https://www.nsa.gov/"),
    ("CIA reading room, 2017", "https://web.archive.org/web/2017/https://www.cia.gov/library/readingroom/"),
    ("Open the Wayback Machine", "https://web.archive.org/"),
]
tm = st.columns(2)
for j, (label, url) in enumerate(TRIPS):
    tm[j % 2].link_button(label, url, width="stretch")
st.caption("Tip: every result above also has a 🕰 Saved copy link, and Find my words inside uses a saved "
           "copy automatically when a document has been taken down.")

if ss.get("scroll_to"):
    _scroll(ss.pop("scroll_to"))

# ── Daily Mystery: the very end of the app ─────────────────────────────────────
st.divider()
daily_mystery_card()
st.divider()
def _set_view(v):
    ss.view_pref = v
    st.query_params.pop("view", None)


st.button("📱 Switch to phone layout" if WIDE else "🖥 Switch to desktop layout", key="view-toggle",
          on_click=_set_view, args=("phone" if WIDE else "desktop",), type="tertiary")
st.markdown('<div class="q-label">FOUND SOMETHING GOOD? PASS IT ON</div>', unsafe_allow_html=True)
share_site_button()
st.markdown('<div class="ver">Version 108 · Archive Hunter 2.0 · updated Oct 11, 2026</div>', unsafe_allow_html=True)
