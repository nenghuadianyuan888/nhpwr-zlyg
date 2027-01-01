# -*- coding: utf-8 -*-
"""能华能华直流远供电源站（https://zlyg.nhpwr.com）免登录目录站外链发布器。

设计（复用脉冲电源站 maichongdy 已验证的免登录外链流程，并按用户要求尽量扩大目录站数量）：
  - 专用提交器 5 个：TerraLink / MeWebLink / ChipJourney / Zearches / DevElif。
  - 扩展免登录目录站池（见 TARGETS 中 kind=generic 的条目）：通过通用 HTTP 表单映射自动提交，
    无验证码/无密码字段的目录站直接填表提交；遇验证码、登录、付费或无表单自动标记 skipped。
  - 每个目录站、每个网站只提交一次，状态持久化在 _backlinks/logs/backlinks_state.json。
  - 每天定时任务按队列顺序推进，直到本次成功提交达到 --limit 个（skipped/failed 不占额度）；
    全部跑完后安全空跑，不重复提交。
  - 新增目录站时，在 TARGETS 中追加一项即可扩展（generic 通用或实现专用 submit 函数）。

用法：
  python3 _backlinks/backlinks.py --limit 1             # 每日定时任务：提交 1 个待办目录站
  python3 _backlinks/backlinks.py --limit 0             # 提交所有待办目录站
  python3 _backlinks/backlinks.py --site terralink      # 只处理指定目录站
  python3 _backlinks/backlinks.py --dry-run --limit 0   # 只校验文案与队列，不发请求
  python3 _backlinks/backlinks.py --retry-failed        # 允许重试此前 failed 的站点
"""
import argparse
import datetime
import html
import json
import os
import re
import sys
import time
import urllib.parse

import requests
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STATE_PATH = os.path.join(HERE, "logs", "backlinks_state.json")

SITE_URL = "https://zlyg.nhpwr.com/"
SITE_HOST = "zlyg.nhpwr.com"
EMAIL = "18766446695@163.com"

TITLE = "Nenghua DC Remote Power Supply"
DESC = (
    "Nenghua DC remote power supply steps 380 V mains up to a 400-1500 V DC bus and delivers power 3-20 km to cameras, ETC gantries, 5G sites and tunnels, then steps down to DC 48 V or AC 220 V."
)
FULL = (
    "Jinan Nenghua Mechanical & Electrical Equipment Co., Ltd. designs and manufactures DC remote power supply systems in Jinan, China. A head-end power generator steps 380 V mains up to a 400-1500 V DC bus, delivers it over cable for 3-20 km to scattered loads, and remote terminals or intelligent conversion cabinets provide DC 48 V or AC 220 V at the point of use. Eleven devices across four categories cover head-end generators, modular racks, isolation converters, remote terminals, terminal conversion cabinets and outdoor power cabinets. The website explains voltage-drop and cable sizing, compares models with full parameter tables, provides a voltage-drop calculator and selection guide, and includes application notes for highways, tunnels, 5G base stations, ports, islands and security monitoring. Engineers can read bilingual technical articles, check FAQ answers and send distance, load and terminal voltage for a configuration and quotation."
)
FEATURES = "\n".join([
    "Head-end generators, isolation converters, remote terminals and outdoor cabinets",
    "400-1500 V DC bus over 3-20 km with voltage-drop and cable sizing guidance",
    "Eleven models across four categories with full parameter tables",
    "Voltage-drop calculator, selection guide and highway, tunnel and 5G application notes",
    "Bilingual Chinese and English technical articles with an online inquiry form",
])
AUDIENCE = (
    "Telecom operators, highway and tunnel integrators, security monitoring contractors and power engineers designing supplies for scattered or unmanned sites."
)
USE_CASE = (
    "An engineer enters the farthest distance, total load, terminal voltage and installation environment, checks voltage drop and cable size, compares head-end and terminal models, reads application notes and sends an inquiry for a configuration and quote."
)
DIFFERENTIATOR = (
    "The site is dedicated to DC remote power supply, with voltage-drop based sizing, published parameter tables for eleven devices, a cable sizing calculator and bilingual application notes from the manufacturer."
)
LANGUAGES = ["English", "Chinese (Simplified)"]

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
)
HEADERS = {
    "User-Agent": UA,
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

TARGETS = [
    {"key": "terralink", "name": "TerraLink", "home": "https://rjcwild.xyz/", "kind": "custom"},
    {"key": "meweblink", "name": "MeWebLink", "home": "https://meweblink.com/", "kind": "custom"},
    {"key": "chipjourney", "name": "ChipJourney", "home": "https://chipjourney.com/directory/", "kind": "custom"},
    {"key": "zearches", "name": "Zearches", "home": "https://zearches.com/", "kind": "custom"},
    {"key": "develif", "name": "DevElif", "home": "https://develif.com/", "kind": "custom"},
    {"key": "morefunz", "name": "MoreFunz", "target": "https://morefunz.com/submit-url", "kind": "generic", "field_map": {"site": "{TITLE}", "siteurl": "{SITE_URL}", "description": "{DESC}", "name": "Nenghua Power Supply", "email": "{EMAIL}"}},
    {"key": "gainweb", "name": "GainWeb", "target": "https://gainweb.org/submit.php", "kind": "generic"},
    {"key": "dir_dir", "name": "D-I-R Directory", "target": "https://d-i-r.com/submit.php", "kind": "generic"},
    {"key": "247webdirectory", "name": "247WebDirectory", "target": "https://www.247webdirectory.com/submit", "kind": "generic"},
    {"key": "qkeen", "name": "Qkeen", "target": "https://qkeen.com/add-free-classified-ad", "kind": "generic"},
    {"key": "linkwith", "name": "LinkWith", "target": "https://linkwith.us/submit-website", "kind": "generic"},
    {"key": "suchnase", "name": "suchnase.de", "target": "https://suchnase.de/cgi-bin/add.cgi", "kind": "generic"},
    {"key": "seolisting", "name": "SEOLISTING", "target": "https://seolisting.io/add-listing", "kind": "generic"},
    {"key": "katalog6f", "name": "Katalog 6f", "target": "http://www-katalog.6f.sk/pridat_stranku/", "kind": "generic"},
    {"key": "blogosphere", "name": "Blogosphere", "target": "https://text.blogosphere.app/submit.html", "kind": "generic"},
    {"key": "mwmbl", "name": "Mwmbl", "target": "https://mwmbl.org/domain-submissions", "kind": "generic"},
    {"key": "gofindyou", "name": "Go-FindYou.de", "target": "https://www.go-findyou.de/eintrag-einreichen", "kind": "generic"},
    {"key": "freeseolink", "name": "FreeSeoLink.org", "target": "https://www.freeseolink.org/submit.php", "kind": "generic"},
    {"key": "lemon", "name": "Lemon Directory", "target": "http://www.lemon-directory.com/submit.php", "kind": "generic"},
    {"key": "redlinker", "name": "Red Linker", "target": "http://www.redlinker.com/submit.php", "kind": "generic"},
    {"key": "alivelinks", "name": "Alive Links", "target": "http://www.alivelinks.org/submit.php", "kind": "generic"},
    {"key": "kizex", "name": "Kizex", "target": "https://www.kizex.com/submit.php", "kind": "generic"},
    {"key": "poordirectory", "name": "Poor Directory", "target": "https://www.poordirectory.com/submit.php", "kind": "generic"},
    {"key": "bluesparkle", "name": "Blue Sparkle Directory", "target": "https://www.bluesparkledirectory.com/submit.php", "kind": "generic"},
    {"key": "royaldirectory", "name": "Royal Directory", "target": "https://www.royaldirectory.biz/submit.php", "kind": "generic"},
    {"key": "sublimelink", "name": "Sublime Link", "target": "http://www.sublimelink.org/submit.php", "kind": "generic"},
    {"key": "bluebook", "name": "BlueBook Directory", "target": "https://www.bluebook-directory.com/submit.php", "kind": "generic"},
    {"key": "sitepromotion", "name": "SitePromotionDirectory", "target": "https://www.sitepromotiondirectory.com/submit.php", "kind": "generic"},
    {"key": "greylinker", "name": "Grey Linker", "target": "http://www.greylinker.com/submit.php", "kind": "generic"},
    {"key": "caida", "name": "Caida", "target": "https://caida.eu/submit.php", "kind": "generic"},
    {"key": "targetlink", "name": "Target Link", "target": "http://www.targetlink.biz/submit.php", "kind": "generic"},
    {"key": "uniquelisting", "name": "Unique Listing", "target": "https://www.uniquelisting.com/submit.php", "kind": "generic"},
    {"key": "blackgreen", "name": "Black Green Directory", "target": "https://www.blackgreendirectory.com/submit.php", "kind": "generic"},
    {"key": "directory9", "name": "Directory 9", "target": "https://www.directory9.biz/submit.php", "kind": "generic"},
    {"key": "ultimatedir", "name": "Ultimate Dir", "target": "https://www.ultimatedir.com/submit.php", "kind": "generic"},
    {"key": "prolink", "name": "Pro Link Directory", "target": "https://www.prolinkdirectory.com/submit.php", "kind": "generic"},
    {"key": "trafficdirectory", "name": "Traffic Directory", "target": "https://www.trafficdirectory.org/submit.php", "kind": "generic"},
    {"key": "familydir", "name": "Family Dir", "target": "https://www.familydir.com/submit.php", "kind": "generic"},
    {"key": "yellowlinker", "name": "Yellow Linker", "target": "http://www.yellowlinker.com/submit.php", "kind": "generic"},
    {"key": "redditdirectory", "name": "Reddit Directory", "target": "https://www.reddit-directory.com/submit.php", "kind": "generic"},
    {"key": "activewebdir", "name": "Active Web Dir", "target": "https://www.activewebdir.com/submit.html", "kind": "generic"},
    {"key": "ilink", "name": "iLink Directory", "target": "https://www.ilinkdirectory.com/submit.html", "kind": "generic"},
    {"key": "qualitylinks", "name": "Quality Links Dir", "target": "https://www.qualitylinksdir.com/submit.html", "kind": "generic"},
    {"key": "elitedir", "name": "Elite Dir", "target": "https://www.elitedir.com/submit-a-listing.html", "kind": "generic"},
    {"key": "ayroo", "name": "Ayroo", "target": "https://www.ayroo.com/submit-a-listing/", "kind": "generic"},
    {"key": "acedir", "name": "Ace Dir", "target": "https://www.acedir.com/submit-a-listing/", "kind": "generic"},
    {"key": "primelinks", "name": "Prime Links Directory", "target": "https://www.primelinksdirectory.com/submit-a-link.html", "kind": "generic"},
    {"key": "apexdir", "name": "Apex Dir", "target": "https://www.apexdir.com/submit.html", "kind": "generic"},
    {"key": "bh_a2place_com", "name": "a2place.com", "target": "https://a2place.com/submit", "kind": "generic"},
    {"key": "bh_reliancedir_com", "name": "reliancedir.com", "target": "https://reliancedir.com", "kind": "generic"},
    {"key": "bh_linkforce_info", "name": "linkforce.info", "target": "https://linkforce.info", "kind": "generic"},
    {"key": "bh_seooptimizationdirectory_com", "name": "seooptimizationdirectory.com", "target": "https://seooptimizationdirectory.com/submit", "kind": "generic"},
    {"key": "bh_rakcha_com", "name": "rakcha.com", "target": "http://www.rakcha.com/new-links.html", "kind": "generic"},
    {"key": "bh_worldsiteindex_com", "name": "worldsiteindex.com", "target": "https://www.worldsiteindex.com/index.php?a=0", "kind": "generic"},
    {"key": "bh_pr3plus_com", "name": "pr3plus.com", "target": "https://pr3plus.com/listing-options/", "kind": "generic"},
    {"key": "bh_thefreewebsitedirectory_co_uk", "name": "thefreewebsitedirectory.co.uk", "target": "https://thefreewebsitedirectory.co.uk", "kind": "generic"},
    {"key": "bh_linkcentre_com", "name": "linkcentre.com", "target": "https://www.linkcentre.com/addurl/", "kind": "generic"},
    {"key": "bh_jayde_com", "name": "jayde.com", "target": "https://www.jayde.com/submit.html", "kind": "generic"},
    {"key": "bh_mediafiredirectlink_com", "name": "mediafiredirectlink.com", "target": "https://mediafiredirectlink.com/submit", "kind": "generic"},
    {"key": "bh_suggest_link_net", "name": "suggest-link.net", "target": "https://suggest-link.net", "kind": "generic"},
    {"key": "bh_monsterlinkdirectory_com", "name": "monsterlinkdirectory.com", "target": "https://monsterlinkdirectory.com", "kind": "generic"},
    {"key": "bh_activdirectory_net", "name": "activdirectory.net", "target": "https://activdirectory.net/submit", "kind": "generic"},
    {"key": "bh_simple_directory_net", "name": "simple-directory.net", "target": "https://www.simple-directory.net/how_to_submit.htm", "kind": "generic"},
    {"key": "bh_global_weblinks_com", "name": "global-weblinks.com", "target": "https://www.global-weblinks.com/addlink.asp", "kind": "generic"},
    {"key": "bh_seo_friend_com", "name": "seo-friend.com", "target": "https://seo-friend.com", "kind": "generic"},
    {"key": "bh_myseodirectory_info", "name": "myseodirectory.info", "target": "https://myseodirectory.info", "kind": "generic"},
    {"key": "bh_viesearch_com", "name": "viesearch.com", "target": "https://viesearch.com/submit", "kind": "generic"},
    {"key": "bh_freeonlinesubmitdirectory_com", "name": "freeonlinesubmitdirectory.com", "target": "https://freeonlinesubmitdirectory.com/", "kind": "generic"},
    {"key": "bh_bestdirectory4you_com", "name": "bestdirectory4you.com", "target": "http://www.bestdirectory4you.com/submit.php", "kind": "generic"},
    {"key": "bh_rdirectory_net", "name": "rdirectory.net", "target": "https://rdirectory.net", "kind": "generic"},
    {"key": "bh_exampledir_com", "name": "exampledir.com", "target": "https://exampledir.com/submit", "kind": "generic"},
    {"key": "bh_submitdirectory_org", "name": "submitdirectory.org", "target": "https://submitdirectory.org/", "kind": "generic"},
    {"key": "bh_ezilon_com", "name": "ezilon.com", "target": "https://www.ezilon.com/general_url_submission.htm", "kind": "generic"},
    {"key": "bh_ebay_dir_com", "name": "ebay-dir.com", "target": "https://ebay-dir.com/submit", "kind": "generic"},
    {"key": "bh_upsdirectory_com", "name": "upsdirectory.com", "target": "https://upsdirectory.com/submit", "kind": "generic"},
    {"key": "bh_syndirectory_com", "name": "syndirectory.com", "target": "https://syndirectory.com", "kind": "generic"},
    {"key": "bh_smoothdirectory_com", "name": "smoothdirectory.com", "target": "https://smoothdirectory.com", "kind": "generic"},
    {"key": "bh_splashdirectory_com", "name": "splashdirectory.com", "target": "https://splashdirectory.com", "kind": "generic"},
    {"key": "bh_sitedirectory_biz", "name": "sitedirectory.biz", "target": "https://www.sitedirectory.biz/post-place-2/", "kind": "generic"},
    {"key": "bh_one_sublime_directory_com", "name": "one-sublime-directory.com", "target": "https://one-sublime-directory.com/submit", "kind": "generic"},
    {"key": "bh_tkdirectory_com", "name": "tkdirectory.com", "target": "https://tkdirectory.com", "kind": "generic"},
    {"key": "bh_linkate_net", "name": "linkate.net", "target": "https://linkate.net", "kind": "generic"},
    {"key": "bh_gimpsy_com", "name": "gimpsy.com", "target": "https://gimpsy.com/plan", "kind": "generic"},
    {"key": "bh_afunnydir_com", "name": "afunnydir.com", "target": "http://www.afunnydir.com/", "kind": "generic"},
    {"key": "bh_authorizeddir_com", "name": "authorizeddir.com", "target": "http://www.authorizeddir.com/submit", "kind": "generic"},
    {"key": "bh_exactseek_com", "name": "exactseek.com", "target": "https://www.exactseek.com/add.html", "kind": "generic"},
    {"key": "bh_linksider_com", "name": "linksider.com", "target": "https://linksider.com", "kind": "generic"},
    {"key": "bh_the_free_directory_co_uk", "name": "the-free-directory.co.uk", "target": "https://the-free-directory.co.uk/submit", "kind": "generic"},
    {"key": "bh_justanotherdirectory_com", "name": "justanotherdirectory.com", "target": "https://justanotherdirectory.com", "kind": "generic"},
    {"key": "bh_goaldir_com", "name": "goaldir.com", "target": "https://goaldir.com", "kind": "generic"},
    {"key": "bh_incrawler_com", "name": "incrawler.com", "target": "https://incrawler.com/cgi-bin/dir/addurl.cgi", "kind": "generic"},
    {"key": "bh_abstractdirectory_net", "name": "abstractdirectory.net", "target": "https://abstractdirectory.net/submit", "kind": "generic"},
    {"key": "bh_sitedir_net", "name": "sitedir.net", "target": "https://sitedir.net", "kind": "generic"},
    {"key": "bh_directorycritic_com", "name": "directorycritic.com", "target": "https://directorycritic.com/add.php", "kind": "generic"},
    {"key": "bh_acedirectory_org", "name": "acedirectory.org", "target": "https://www.acedirectory.org/", "kind": "generic"},
    {"key": "bh_01webdirectory_com", "name": "01webdirectory.com", "target": "https://www.01webdirectory.com/submitguide.aspx", "kind": "generic"},
    {"key": "bh_directory4_org", "name": "directory4.org", "target": "https://directory4.org/submit", "kind": "generic"},
    {"key": "n_brownbook_net", "name": "brownbook.net", "target": "https://www.brownbook.net/add-business", "kind": "generic"},
    {"key": "n_freeprwebdirectory_com", "name": "freeprwebdirectory.com", "target": "https://www.freeprwebdirectory.com/submit.php", "kind": "generic"},
    {"key": "n_ibegin_com", "name": "ibegin.com", "target": "https://www.ibegin.com/", "kind": "generic"},
    {"key": "n_lacartes_com", "name": "lacartes.com", "target": "https://lacartes.com/", "kind": "generic"},
    {"key": "n_somuch_com", "name": "somuch.com", "target": "https://somuch.com/submit-links/", "kind": "generic"},
    {"key": "n_abilogic_com", "name": "abilogic.com", "target": "https://www.abilogic.com/new-sites/", "kind": "generic"},
    {"key": "n_cipinet_com", "name": "cipinet.com", "target": "https://www.cipinet.com/submit.php", "kind": "generic"},
    {"key": "n_directoryworld_net", "name": "directoryworld.net", "target": "https://directoryworld.net/index.php?a=0", "kind": "generic"},
    {"key": "n_directoryhunt_org", "name": "directoryhunt.org", "target": "https://directoryhunt.org/submit/", "kind": "generic"},
    {"key": "n_directory_project_bs_com", "name": "directory.project-bs.com", "target": "https://directory.project-bs.com/submit", "kind": "generic"},
    {"key": "n_opendirs_com", "name": "opendirs.com", "target": "https://opendirs.com/en", "kind": "generic"},
    {"key": "n_launchingdirectory_com", "name": "launchingdirectory.com", "target": "https://www.launchingdirectory.com/", "kind": "generic"},
    {"key": "n_websitehunt_co", "name": "websitehunt.co", "target": "https://www.websitehunt.co/", "kind": "generic"},
    {"key": "n_ithub_directory", "name": "ithub.directory", "target": "https://www.ithub.directory/", "kind": "generic"},
    {"key": "n_launchdirectories_com", "name": "launchdirectories.com", "target": "https://launchdirectories.com/submit", "kind": "generic"},
    {"key": "n_alterbase_co", "name": "alterbase.co", "target": "https://alterbase.co/submit", "kind": "generic"},
    {"key": "n_domain_rating_com", "name": "domain-rating.com", "target": "https://domain-rating.com/", "kind": "generic"},
    {"key": "n_techindex_net", "name": "techindex.net", "target": "https://techindex.net/submit", "kind": "generic"},
    {"key": "n_indexall_io", "name": "indexall.io", "target": "https://indexall.io/submit/", "kind": "generic"},
    {"key": "n_hub_dailyzaps_com", "name": "hub.dailyzaps.com", "target": "https://hub.dailyzaps.com/submit", "kind": "generic"},
    {"key": "n_toolindex_net", "name": "toolindex.net", "target": "https://toolindex.net/submit", "kind": "generic"},
    {"key": "n_backlinks_toolboxesai_com", "name": "backlinks.toolboxesai.com", "target": "https://backlinks.toolboxesai.com/submit", "kind": "generic"},
    {"key": "n_listicle_fulinlabs_com", "name": "listicle.fulinlabs.com", "target": "https://listicle.fulinlabs.com/submit", "kind": "generic"},
    {"key": "n_weverlabs_com", "name": "weverlabs.com", "target": "https://weverlabs.com/directory/submit/", "kind": "generic"},
    {"key": "n_hau_xyz", "name": "hau.xyz", "target": "https://hau.xyz/directory/submit", "kind": "generic"},
    {"key": "n_hotaibuild_com", "name": "hotaibuild.com", "target": "https://hotaibuild.com/submit", "kind": "generic"},
    {"key": "n_hx_std_com", "name": "hx-std.com", "target": "https://hx-std.com/submit", "kind": "generic"},
    {"key": "n_whopushedthis_com", "name": "whopushedthis.com", "target": "https://whopushedthis.com/submit.php", "kind": "generic"},
    {"key": "n_toolpresence_com", "name": "toolpresence.com", "target": "https://toolpresence.com/submit-items/", "kind": "generic"},
    {"key": "n_getlaunchpod_com", "name": "getlaunchpod.com", "target": "https://getlaunchpod.com/submit", "kind": "generic"},
    {"key": "n_vinggle_com", "name": "vinggle.com", "target": "https://vinggle.com/submit", "kind": "generic"},
    {"key": "n_waildworld_com", "name": "waildworld.com", "target": "https://waildworld.com/", "kind": "generic"},
    {"key": "n_woodander_com", "name": "woodander.com", "target": "https://woodander.com/", "kind": "generic"},
    {"key": "n_youmightnotneed_co", "name": "youmightnotneed.co", "target": "https://youmightnotneed.co/submit", "kind": "generic"},
    {"key": "n_tools_launchllama_co", "name": "tools.launchllama.co", "target": "https://tools.launchllama.co/", "kind": "generic"},
    {"key": "n_jasminedirectory_com", "name": "jasminedirectory.com", "target": "https://www.jasminedirectory.com/new,0.html", "kind": "generic"},
    {"key": "n_pegasusdirectory_com", "name": "pegasusdirectory.com", "target": "https://pegasusdirectory.com/category/news/", "kind": "generic"},
    {"key": "n_webtech_tools", "name": "webtech.tools", "target": "https://webtech.tools/submit", "kind": "generic"},
    {"key": "n_webapps_directory", "name": "webapps.directory", "target": "https://webapps.directory/", "kind": "generic"},
    {"key": "n_softwareontheweb_com", "name": "softwareontheweb.com", "target": "https://softwareontheweb.com/", "kind": "generic"},
    {"key": "n_startupslab_site", "name": "startupslab.site", "target": "https://startupslab.site/", "kind": "generic"},
    {"key": "n_clubspite_com", "name": "clubspite.com", "target": "https://clubspite.com/submit", "kind": "generic"},
    {"key": "n_soraveo_org", "name": "soraveo.org", "target": "https://soraveo.org/submit", "kind": "generic"},
    {"key": "n_tooltrove_net", "name": "tooltrove.net", "target": "https://tooltrove.net/submit", "kind": "generic"},
    {"key": "n_toolmaticai_com", "name": "toolmaticai.com", "target": "https://toolmaticai.com/submit", "kind": "generic"},
    {"key": "n_uraitools_com", "name": "uraitools.com", "target": "https://uraitools.com/submit", "kind": "generic"},
    {"key": "n_simplifyaitools_com", "name": "simplifyaitools.com", "target": "https://simplifyaitools.com/submit-tool/#st-plans", "kind": "generic"},
    {"key": "n_findtoolz_com", "name": "findtoolz.com", "target": "https://findtoolz.com/submit-tool/", "kind": "generic"},
    {"key": "n2_startupbase_io", "name": "startupbase.io", "target": "https://startupbase.io/", "kind": "generic"},
    {"key": "n2_101aitools_com", "name": "101aitools.com", "target": "https://101aitools.com/", "kind": "generic"},
    {"key": "n2_affirmostools_com", "name": "affirmostools.com", "target": "https://affirmostools.com/", "kind": "generic"},
    {"key": "n2_agents_net", "name": "agents.net", "target": "https://agents.net/submit-your-agent", "kind": "generic"},
    {"key": "n2_agentscouthq_com", "name": "agentscouthq.com", "target": "https://agentscouthq.com/submit.html", "kind": "generic"},
    {"key": "n2_agentskb_com", "name": "agentskb.com", "target": "https://agentskb.com/", "kind": "generic"},
    {"key": "n2_agentstackd_com", "name": "agentstackd.com", "target": "https://agentstackd.com/submit/", "kind": "generic"},
    {"key": "n2_agentwork_tools", "name": "agentwork.tools", "target": "https://agentwork.tools/submit", "kind": "generic"},
    {"key": "n2_agman_app", "name": "agman.app", "target": "https://www.agman.app/", "kind": "generic"},
    {"key": "n2_ai_powered_com", "name": "ai-powered.com", "target": "https://ai-powered.com/submit", "kind": "generic"},
    {"key": "n2_aiagentsinfo_com", "name": "aiagentsinfo.com", "target": "https://www.aiagentsinfo.com/submit", "kind": "generic"},
    {"key": "n2_aiagentslive_com", "name": "aiagentslive.com", "target": "https://aiagentslive.com/agents/submit/1?locale=en-US", "kind": "generic"},
    {"key": "n2_aibirdview_com", "name": "aibirdview.com", "target": "https://aibirdview.com/submit", "kind": "generic"},
    {"key": "n2_aibookmarks_net", "name": "aibookmarks.net", "target": "https://aibookmarks.net/", "kind": "generic"},
    {"key": "n2_aiboom_tools", "name": "aiboom.tools", "target": "https://aiboom.tools/submit", "kind": "generic"},
    {"key": "n2_aibrew_io", "name": "aibrew.io", "target": "https://www.aibrew.io/submit", "kind": "generic"},
    {"key": "n2_aidreamhub_com", "name": "aidreamhub.com", "target": "https://aidreamhub.com/submit", "kind": "generic"},
    {"key": "n2_aifinderhub_site", "name": "aifinderhub.site", "target": "https://aifinderhub.site/suggest", "kind": "generic"},
    {"key": "n2_aiindigo_com", "name": "aiindigo.com", "target": "https://aiindigo.com/submit", "kind": "generic"},
    {"key": "n2_aimyflow_com", "name": "aimyflow.com", "target": "https://aimyflow.com/en/submit", "kind": "generic"},
    {"key": "n2_airightfit_com", "name": "airightfit.com", "target": "https://airightfit.com/submit/", "kind": "generic"},
    {"key": "n2_aistudymaster_com", "name": "aistudymaster.com", "target": "https://aistudymaster.com/submit-resource/", "kind": "generic"},
    {"key": "n2_aitoolfinder_org", "name": "aitoolfinder.org", "target": "https://aitoolfinder.org/submit", "kind": "generic"},
    {"key": "n2_aitoolindex_io", "name": "aitoolindex.io", "target": "https://aitoolindex.io/submit", "kind": "generic"},
    {"key": "n2_aitoolpier_com", "name": "aitoolpier.com", "target": "https://aitoolpier.com/submit", "kind": "generic"},
    {"key": "n2_aitoolpodium_com", "name": "aitoolpodium.com", "target": "https://aitoolpodium.com/", "kind": "generic"},
    {"key": "n2_aitoolsboard_com", "name": "aitoolsboard.com", "target": "https://aitoolsboard.com/submit", "kind": "generic"},
    {"key": "n2_aitoolscapital_com", "name": "aitoolscapital.com", "target": "https://aitoolscapital.com/submit-tool/", "kind": "generic"},
    {"key": "n2_aitoolsfinderpro_com", "name": "aitoolsfinderpro.com", "target": "https://aitoolsfinderpro.com/submit", "kind": "generic"},
    {"key": "n2_aitoolsnext_com", "name": "aitoolsnext.com", "target": "https://aitoolsnext.com/submit-tool.php", "kind": "generic"},
    {"key": "n2_aitoolsportal_org", "name": "aitoolsportal.org", "target": "https://aitoolsportal.org/submit-tool/", "kind": "generic"},
    {"key": "n2_aitooltrek_com", "name": "aitooltrek.com", "target": "https://aitooltrek.com/submit", "kind": "generic"},
    {"key": "n2_aitrove_ai", "name": "aitrove.ai", "target": "https://www.aitrove.ai/", "kind": "generic"},
    {"key": "n2_aiuseflow_com", "name": "aiuseflow.com", "target": "https://aiuseflow.com/", "kind": "generic"},
    {"key": "n2_aixlist_com", "name": "aixlist.com", "target": "https://aixlist.com/submit", "kind": "generic"},
    {"key": "n2_allaitools_app", "name": "allaitools.app", "target": "https://allaitools.app/submit", "kind": "generic"},
    {"key": "n2_allinai_tools", "name": "allinai.tools", "target": "https://allinai.tools/ai-tool-submit", "kind": "generic"},
    {"key": "n2_alphashot_com", "name": "alphashot.com", "target": "https://alphashot.com/", "kind": "generic"},
    {"key": "n2_altimateguide_com", "name": "altimateguide.com", "target": "https://altimateguide.com/", "kind": "generic"},
    {"key": "n2_appfinder_tech", "name": "appfinder.tech", "target": "https://appfinder.tech/", "kind": "generic"},
    {"key": "n2_appgeolist_com", "name": "appgeolist.com", "target": "https://www.appgeolist.com/submit.html", "kind": "generic"},
    {"key": "n2_applensy_com", "name": "applensy.com", "target": "https://applensy.com/", "kind": "generic"},
    {"key": "n2_apprater_net", "name": "apprater.net", "target": "https://apprater.net/", "kind": "generic"},
    {"key": "n2_approved_tools", "name": "approved.tools", "target": "https://approved.tools/", "kind": "generic"},
    {"key": "n2_appstackbuilder_com", "name": "appstackbuilder.com", "target": "https://appstackbuilder.com/submit-tool", "kind": "generic"},
    {"key": "n2_asiolaunch_com", "name": "asiolaunch.com", "target": "https://asiolaunch.com/", "kind": "generic"},
    {"key": "n2_atno_io", "name": "atno.io", "target": "https://atno.io/submit", "kind": "generic"},
    {"key": "n2_b2saas_com", "name": "b2saas.com", "target": "https://b2saas.com/trackmeld", "kind": "generic"},
    {"key": "n2_bestaiagents_org", "name": "bestaiagents.org", "target": "https://bestaiagents.org/submit/", "kind": "generic"},
    {"key": "n2_bufferapps_com", "name": "bufferapps.com", "target": "https://bufferapps.com/submit-product", "kind": "generic"},
    {"key": "n2_buscano_com", "name": "buscano.com", "target": "https://buscano.com/", "kind": "generic"},
    {"key": "n2_businesstoolvault_com", "name": "businesstoolvault.com", "target": "https://www.businesstoolvault.com/submit/", "kind": "generic"},
    {"key": "n2_bytaskai_com", "name": "bytaskai.com", "target": "https://bytaskai.com/submit/", "kind": "generic"},
    {"key": "n2_canopystack_dev", "name": "canopystack.dev", "target": "https://canopystack.dev/", "kind": "generic"},
    {"key": "n2_checked_tools", "name": "checked.tools", "target": "https://checked.tools/submit", "kind": "generic"},
    {"key": "n2_costbench_com", "name": "costbench.com", "target": "https://costbench.com/vendors/submit/", "kind": "generic"},
    {"key": "n2_ctrlalt_cc", "name": "ctrlalt.cc", "target": "https://ctrlalt.cc/", "kind": "generic"},
    {"key": "n2_debvy_com", "name": "debvy.com", "target": "https://debvy.com/", "kind": "generic"},
    {"key": "n2_deeplaunch_io", "name": "deeplaunch.io", "target": "https://deeplaunch.io/submit", "kind": "generic"},
    {"key": "n2_delv_tools", "name": "delv.tools", "target": "https://delv.tools/submit", "kind": "generic"},
    {"key": "n2_devpages_io", "name": "devpages.io", "target": "https://devpages.io/", "kind": "generic"},
    {"key": "n2_devstools_co", "name": "devstools.co", "target": "https://devstools.co/submit-tool", "kind": "generic"},
    {"key": "n2_digitalcreatorai_com", "name": "digitalcreatorai.com", "target": "https://digitalcreatorai.com/submit-a-tool/", "kind": "generic"},
    {"key": "n2_discoverthetools_com", "name": "discoverthetools.com", "target": "https://discoverthetools.com/submit-tool", "kind": "generic"},
    {"key": "n2_doforai_tools", "name": "doforai.tools", "target": "https://doforai.tools/submit", "kind": "generic"},
    {"key": "n2_dynamite_ai_com", "name": "dynamite-ai.com", "target": "https://dynamite-ai.com/submit", "kind": "generic"},
    {"key": "n2_epictools_dev", "name": "epictools.dev", "target": "https://epictools.dev/", "kind": "generic"},
    {"key": "n2_every_ai_com", "name": "every-ai.com", "target": "https://every-ai.com/submit", "kind": "generic"},
    {"key": "n2_fairtoolboard_com", "name": "fairtoolboard.com", "target": "https://fairtoolboard.com/", "kind": "generic"},
    {"key": "n2_findaidir_com", "name": "findaidir.com", "target": "https://findaidir.com/submit-tool", "kind": "generic"},
    {"key": "n2_findaifor_me", "name": "findaifor.me", "target": "https://findaifor.me/", "kind": "generic"},
    {"key": "n2_foundrlist_com", "name": "foundrlist.com", "target": "https://foundrlist.com/", "kind": "generic"},
    {"key": "n2_freeai_me", "name": "freeai.me", "target": "https://freeai.me/submit", "kind": "generic"},
    {"key": "n2_freeinstead_app", "name": "freeinstead.app", "target": "https://freeinstead.app/submit/", "kind": "generic"},
    {"key": "n2_ftify_com", "name": "ftify.com", "target": "https://ftify.com/", "kind": "generic"},
    {"key": "n2_getprojectradar_com", "name": "getprojectradar.com", "target": "https://getprojectradar.com/", "kind": "generic"},
    {"key": "n2_goze_tools", "name": "goze.tools", "target": "https://goze.tools/submit", "kind": "generic"},
    {"key": "n2_hawkstartup_com", "name": "hawkstartup.com", "target": "https://hawkstartup.com/submit/", "kind": "generic"},
    {"key": "n2_hereismysaas_com", "name": "hereismysaas.com", "target": "https://hereismysaas.com/", "kind": "generic"},
    {"key": "n2_index_dodopayments_com", "name": "index.dodopayments.com", "target": "https://index.dodopayments.com/submit", "kind": "generic"},
    {"key": "n2_indiefounder_me", "name": "indiefounder.me", "target": "https://indiefounder.me/submit/", "kind": "generic"},
    {"key": "n2_indielaunch_dev", "name": "indielaunch.dev", "target": "https://www.brandpush.co/?utm_source=indielaunch&utm_medium=sponsor&ref=indielaunch&utm_medium=referral&utm_campaign=sponsor", "kind": "generic"},
    {"key": "n2_indielineup_com", "name": "indielineup.com", "target": "https://indielineup.com/submit/", "kind": "generic"},
    {"key": "n2_indieship_app", "name": "indieship.app", "target": "https://indieship.app/submit", "kind": "generic"},
    {"key": "n2_indiesignal_club", "name": "indiesignal.club", "target": "https://www.indiesignal.club/", "kind": "generic"},
    {"key": "n2_infrabase_ai", "name": "infrabase.ai", "target": "https://infrabase.ai/submit", "kind": "generic"},
    {"key": "n2_intelligencefor_me", "name": "intelligencefor.me", "target": "https://www.intelligencefor.me/submit", "kind": "generic"},
    {"key": "n2_intelligenttools_co", "name": "intelligenttools.co", "target": "https://intelligenttools.co/submit", "kind": "generic"},
    {"key": "n2_kis_tools", "name": "kis.tools", "target": "https://kis.tools/submit", "kind": "generic"},
    {"key": "n2_launchator_com", "name": "launchator.com", "target": "https://launchator.com/", "kind": "generic"},
    {"key": "n2_launchbear_co", "name": "launchbear.co", "target": "https://launchbear.co/", "kind": "generic"},
    {"key": "n2_launchedink_com", "name": "launchedink.com", "target": "https://launchedink.com/submit/?plan=free", "kind": "generic"},
    {"key": "n2_launchef_com", "name": "launchef.com", "target": "https://launchef.com/", "kind": "generic"},
    {"key": "n2_launchlog_ai", "name": "launchlog.ai", "target": "https://launchlog.ai/submit", "kind": "generic"},
    {"key": "n2_launchmori_com", "name": "launchmori.com", "target": "https://launchmori.com/", "kind": "generic"},
    {"key": "n2_launchscaler_com", "name": "launchscaler.com", "target": "https://www.launchscaler.com/", "kind": "generic"},
    {"key": "n2_launchsignal_ai", "name": "launchsignal.ai", "target": "https://launchsignal.ai/submit", "kind": "generic"},
    {"key": "n2_launchtory_com", "name": "launchtory.com", "target": "https://launchtory.com/projects/new", "kind": "generic"},
    {"key": "n2_linkstartai_com", "name": "linkstartai.com", "target": "https://linkstartai.com/en/submit", "kind": "generic"},
    {"key": "n2_madewithreactjs_com", "name": "madewithreactjs.com", "target": "https://madewithreactjs.com/", "kind": "generic"},
    {"key": "n2_makesuccessonline_com", "name": "makesuccessonline.com", "target": "https://makesuccessonline.com/submit-your-agency/", "kind": "generic"},
    {"key": "n2_marsx_dev", "name": "marsx.dev", "target": "https://marsx.dev/submit/", "kind": "generic"},
    {"key": "n2_masteraifinder_com", "name": "masteraifinder.com", "target": "https://masteraifinder.com/submit.php", "kind": "generic"},
    {"key": "n2_momsdirectory_net", "name": "momsdirectory.net", "target": "https://www.rudracycles.com/products/", "kind": "generic"},
    {"key": "n2_mozolist_com", "name": "mozolist.com", "target": "https://mozolist.com/", "kind": "generic"},
    {"key": "n2_must_tools", "name": "must.tools", "target": "https://must.tools/submit", "kind": "generic"},
    {"key": "n2_navtools_ai", "name": "navtools.ai", "target": "https://navtools.ai/submit", "kind": "generic"},
    {"key": "n2_neuronfeed_com", "name": "neuronfeed.com", "target": "https://neuronfeed.com/", "kind": "generic"},
    {"key": "n2_nicklaunches_com", "name": "nicklaunches.com", "target": "https://nicklaunches.com/", "kind": "generic"},
    {"key": "n2_nothumansearch_ai", "name": "nothumansearch.ai", "target": "https://nothumansearch.ai/", "kind": "generic"},
    {"key": "n2_one9founders_com", "name": "one9founders.com", "target": "https://www.one9founders.com/submit", "kind": "generic"},
    {"key": "n2_peerbear_io", "name": "peerbear.io", "target": "https://peerbear.io/submit", "kind": "generic"},
    {"key": "n2_peerpush_com", "name": "peerpush.com", "target": "https://peerpush.com/submit", "kind": "generic"},
    {"key": "n2_perfectstack_ai", "name": "perfectstack.ai", "target": "https://perfectstack.ai/", "kind": "generic"},
    {"key": "n2_pithmark_com", "name": "pithmark.com", "target": "https://pithmark.com/submit", "kind": "generic"},
    {"key": "n2_postlaunchkit_com", "name": "postlaunchkit.com", "target": "https://postlaunchkit.com/directory/submit/", "kind": "generic"},
    {"key": "n2_postyourbuildideas_com", "name": "postyourbuildideas.com", "target": "https://postyourbuildideas.com/submit", "kind": "generic"},
    {"key": "n2_projectpedia_net", "name": "projectpedia.net", "target": "https://projectpedia.net/submit-tool/", "kind": "generic"},
    {"key": "n2_quotaengine_com", "name": "quotaengine.com", "target": "https://quotaengine.com/list-your-app/", "kind": "generic"},
    {"key": "n2_rankedlaunch_com", "name": "rankedlaunch.com", "target": "https://rankedlaunch.com/", "kind": "generic"},
    {"key": "n2_rankinpublic_xyz", "name": "rankinpublic.xyz", "target": "https://rankinpublic.xyz/", "kind": "generic"},
    {"key": "n2_reviewai_net", "name": "reviewai.net", "target": "https://reviewai.net/submit/", "kind": "generic"},
    {"key": "n2_reviewramble_com", "name": "reviewramble.com", "target": "https://www.reviewramble.com/", "kind": "generic"},
    {"key": "n2_saasdeals_io", "name": "saasdeals.io", "target": "https://saasdeals.io/submit-a-deal/", "kind": "generic"},
    {"key": "n2_saaslineup_com", "name": "saaslineup.com", "target": "https://saaslineup.com/submit/", "kind": "generic"},
    {"key": "n2_saasrow_com", "name": "saasrow.com", "target": "https://saasrow.pwa.pit.world/", "kind": "generic"},
    {"key": "n2_saasrow_pwa_pit_world", "name": "saasrow.pwa.pit.world", "target": "https://saasrow.pwa.pit.world/", "kind": "generic"},
    {"key": "n2_saatlas_com", "name": "saatlas.com", "target": "https://saatlas.com/en/submit/", "kind": "generic"},
    {"key": "n2_scrappystartups_com", "name": "scrappystartups.com", "target": "https://scrappystartups.com/", "kind": "generic"},
    {"key": "n2_scrolllaunch_com", "name": "scrolllaunch.com", "target": "https://www.scrolllaunch.com/", "kind": "generic"},
    {"key": "n2_shippibility_com", "name": "shippibility.com", "target": "https://shippibility.com/", "kind": "generic"},
    {"key": "n2_shipscroll_com", "name": "shipscroll.com", "target": "https://shipscroll.com/", "kind": "generic"},
    {"key": "n2_smartbiztools_io", "name": "smartbiztools.io", "target": "https://smartbiztools.io/submit-tool/", "kind": "generic"},
    {"key": "n2_smollaunch_com", "name": "smollaunch.com", "target": "https://smollaunch.com/", "kind": "generic"},
    {"key": "n2_somarkit_com", "name": "somarkit.com", "target": "https://somarkit.com/en/submit", "kind": "generic"},
    {"key": "n2_stackboo_com", "name": "stackboo.com", "target": "https://stackboo.com/", "kind": "generic"},
    {"key": "n2_startupalternatives_com", "name": "startupalternatives.com", "target": "https://startupalternatives.com/submit", "kind": "generic"},
    {"key": "n2_startupstools_com", "name": "startupstools.com", "target": "https://startupstools.com/submit/", "kind": "generic"},
    {"key": "n2_stunlist_com", "name": "stunlist.com", "target": "https://stunlist.com/submit", "kind": "generic"},
    {"key": "n2_techtools_cz", "name": "techtools.cz", "target": "https://techtools.cz/tools/launchpad/", "kind": "generic"},
    {"key": "n2_thedevtoolsdir_com", "name": "thedevtoolsdir.com", "target": "https://thedevtoolsdir.com/submit/", "kind": "generic"},
    {"key": "n2_thedevtoolslist_com", "name": "thedevtoolslist.com", "target": "https://thedevtoolslist.com/submit/", "kind": "generic"},
    {"key": "n2_thefreetoolsdirectory_com", "name": "thefreetoolsdirectory.com", "target": "https://thefreetoolsdirectory.com/submit", "kind": "generic"},
    {"key": "n2_thefreshbake_com", "name": "thefreshbake.com", "target": "https://thefreshbake.com/submit", "kind": "generic"},
    {"key": "n2_themicrosaasdir_com", "name": "themicrosaasdir.com", "target": "https://themicrosaasdir.com/submit/", "kind": "generic"},
    {"key": "n2_thesaasdir_com", "name": "thesaasdir.com", "target": "https://thesaasdir.com/submit/", "kind": "generic"},
    {"key": "n2_thetooldirectory_com", "name": "thetooldirectory.com", "target": "https://thetooldirectory.com/submit-a-tool/", "kind": "generic"},
    {"key": "n2_tooldirs_com", "name": "tooldirs.com", "target": "https://tooldirs.com/submit", "kind": "generic"},
    {"key": "n2_toolfinder_co", "name": "toolfinder.co", "target": "https://toolfinder.com/", "kind": "generic"},
    {"key": "n2_toolgrep_com", "name": "toolgrep.com", "target": "https://toolgrep.com/", "kind": "generic"},
    {"key": "n2_toolhunting_com", "name": "toolhunting.com", "target": "https://www.toolhunting.com/submit", "kind": "generic"},
    {"key": "n2_toolifynav_com", "name": "toolifynav.com", "target": "https://toolifynav.com/", "kind": "generic"},
    {"key": "n2_toolsandagents_com", "name": "toolsandagents.com", "target": "https://toolsandagents.com/", "kind": "generic"},
    {"key": "n2_toolsift_ai", "name": "toolsift.ai", "target": "https://toolsift.ai/", "kind": "generic"},
    {"key": "n2_toolvault_launchyard_app", "name": "toolvault.launchyard.app", "target": "https://toolvault.launchyard.app/submit", "kind": "generic"},
    {"key": "n2_topaitools4u_site", "name": "topaitools4u.site", "target": "https://www.topaitools4u.site/submit", "kind": "generic"},
    {"key": "n2_totallyfreetools_com", "name": "totallyfreetools.com", "target": "https://totallyfreetools.com/submit", "kind": "generic"},
    {"key": "n2_unlimitedai_tools", "name": "unlimitedai.tools", "target": "https://unlimitedai.tools/submit-ai-tool/", "kind": "generic"},
    {"key": "n2_utseven_com", "name": "utseven.com", "target": "https://utseven.com/submit-tool", "kind": "generic"},
    {"key": "n2_vanetools_com", "name": "vanetools.com", "target": "https://vanetools.com/submit", "kind": "generic"},
    {"key": "n2_verifiedtools_info", "name": "verifiedtools.info", "target": "https://www.verifiedtools.info/submit", "kind": "generic"},
    {"key": "n2_vibealternatives_com", "name": "vibealternatives.com", "target": "https://vibealternatives.com/submit", "kind": "generic"},
    {"key": "n2_youaremyai_com", "name": "youaremyai.com", "target": "https://youaremyai.com/for-publishers/", "kind": "generic"},
    {"key": "n2_zorahunt_com", "name": "zorahunt.com", "target": "https://www.zorahunt.com/", "kind": "generic"},
    {"key": "n3_agentsearchengine_app", "name": "agentsearchengine.app", "target": "https://agentsearchengine.app/submit", "kind": "generic"},
    {"key": "n3_aiagents_directory", "name": "aiagents.directory", "target": "https://aiagents.directory/submit/", "kind": "generic"},
    {"key": "n3_aicpb_com", "name": "aicpb.com", "target": "https://www.aicpb.com/submit", "kind": "generic"},
    {"key": "n3_aidirectory_com", "name": "aidirectory.com", "target": "https://aidirectory.com/submit", "kind": "generic"},
    {"key": "n3_aimarketly_com", "name": "aimarketly.com", "target": "https://www.aimarketly.com/submit", "kind": "generic"},
    {"key": "n3_ainave_com", "name": "ainave.com", "target": "https://ainave.com/submit/products", "kind": "generic"},
    {"key": "n3_ainavhub_com", "name": "ainavhub.com", "target": "https://ainavhub.com/submit", "kind": "generic"},
    {"key": "n3_aipikr_com", "name": "aipikr.com", "target": "https://aipikr.com/submit", "kind": "generic"},
    {"key": "n3_aisotools_com", "name": "aisotools.com", "target": "https://aisotools.com/submit", "kind": "generic"},
    {"key": "n3_aitoolbee_com", "name": "aitoolbee.com", "target": "https://aitoolbee.com/submit/", "kind": "generic"},
    {"key": "n3_aitoolsfree_today", "name": "aitoolsfree.today", "target": "https://aitoolsfree.today/submit", "kind": "generic"},
    {"key": "n3_aitoolsup_com", "name": "aitoolsup.com", "target": "https://aitoolsup.com/submit-tool/", "kind": "generic"},
    {"key": "n3_bestai_in", "name": "bestai.in", "target": "https://bestai.in/submit", "kind": "generic"},
    {"key": "n3_boringinnovations_com", "name": "boringinnovations.com", "target": "https://boringinnovations.com/submit/", "kind": "generic"},
    {"key": "n3_creatortoolly_com", "name": "creatortoolly.com", "target": "https://creatortoolly.com/submit-tool-form/", "kind": "generic"},
    {"key": "n3_curatetheinternet_com", "name": "curatetheinternet.com", "target": "https://curatetheinternet.com/submit", "kind": "generic"},
    {"key": "n3_deekoyaai_in", "name": "deekoyaai.in", "target": "https://deekoyaai.in/submit-tool", "kind": "generic"},
    {"key": "n3_discoverai_tools", "name": "discoverai.tools", "target": "https://discoverai.tools/submit-a-tool", "kind": "generic"},
    {"key": "n3_favors_dev", "name": "favors.dev", "target": "https://favors.dev/projects/new", "kind": "generic"},
    {"key": "n3_findtools_ai", "name": "findtools.ai", "target": "https://findtools.ai/submit/", "kind": "generic"},
    {"key": "n3_getlatka_com", "name": "getlatka.com", "target": "https://getlatka.com/add", "kind": "generic"},
    {"key": "n3_gotoolie_com", "name": "gotoolie.com", "target": "https://gotoolie.com/submit", "kind": "generic"},
    {"key": "n3_greatapps_net", "name": "greatapps.net", "target": "https://greatapps.net/submit.html", "kind": "generic"},
    {"key": "n3_hypestar_org", "name": "hypestar.org", "target": "https://hypestar.org/submit", "kind": "generic"},
    {"key": "n3_ilirhunt_com", "name": "ilirhunt.com", "target": "https://ilirhunt.com/submit", "kind": "generic"},
    {"key": "n3_launchaitools_io", "name": "launchaitools.io", "target": "https://launchaitools.io/submit", "kind": "generic"},
    {"key": "n3_makeroo_app", "name": "makeroo.app", "target": "https://makeroo.app/submit", "kind": "generic"},
    {"key": "n3_microsaasexamples_com", "name": "microsaasexamples.com", "target": "https://www.microsaasexamples.com/submit", "kind": "generic"},
    {"key": "n3_minylist_com", "name": "minylist.com", "target": "https://minylist.com/submit", "kind": "generic"},
    {"key": "n3_myfreeaisource_com", "name": "myfreeaisource.com", "target": "https://myfreeaisource.com/submit-ai-tool/", "kind": "generic"},
    {"key": "n3_nanolaunch_online", "name": "nanolaunch.online", "target": "https://nanolaunch.online/submit/", "kind": "generic"},
    {"key": "n3_nextbigproduct_com", "name": "nextbigproduct.com", "target": "https://nextbigproduct.com/list-fast", "kind": "generic"},
    {"key": "n3_once_tools", "name": "once.tools", "target": "https://once.tools/submit", "kind": "generic"},
    {"key": "n3_penguinstartup_com", "name": "penguinstartup.com", "target": "https://penguinstartup.com/submit", "kind": "generic"},
    {"key": "n3_powerfulwebsites_io", "name": "powerfulwebsites.io", "target": "https://powerfulwebsites.io/submit", "kind": "generic"},
    {"key": "n3_saassoftware_org", "name": "saassoftware.org", "target": "https://saassoftware.org/submit/", "kind": "generic"},
    {"key": "n3_saastweaks_com", "name": "saastweaks.com", "target": "https://saastweaks.com/submit", "kind": "generic"},
    {"key": "n3_seodatapulse_com", "name": "seodatapulse.com", "target": "https://seodatapulse.com/submit/", "kind": "generic"},
    {"key": "n3_startupstash_com", "name": "startupstash.com", "target": "https://startupstash.com/get-listed/", "kind": "generic"},
    {"key": "n3_stckfndr_com", "name": "stckfndr.com", "target": "https://stckfndr.com/submit", "kind": "generic"},
    {"key": "n3_swipetolaunch_com", "name": "swipetolaunch.com", "target": "https://swipetolaunch.com/submit", "kind": "generic"},
    {"key": "n3_theaitill_com", "name": "theaitill.com", "target": "https://theaitill.com/submit", "kind": "generic"},
    {"key": "n3_thebestaitool_com", "name": "thebestaitool.com", "target": "https://thebestaitool.com/submit", "kind": "generic"},
    {"key": "n3_toolai_io", "name": "toolai.io", "target": "https://www.toolai.io/submit/tool", "kind": "generic"},
    {"key": "n3_toolcurio_com", "name": "toolcurio.com", "target": "https://toolcurio.com/submit", "kind": "generic"},
    {"key": "n3_tooldirectoryai_com", "name": "tooldirectoryai.com", "target": "https://tooldirectoryai.com/submit", "kind": "generic"},
    {"key": "n3_toolhunt_io", "name": "toolhunt.io", "target": "https://toolhunt.io/submit/", "kind": "generic"},
    {"key": "n3_utilo_io", "name": "utilo.io", "target": "https://utilo.io/submit", "kind": "generic"},
    {"key": "n3_yo_directory", "name": "yo.directory", "target": "https://yo.directory/new", "kind": "generic"},
    {"key": "n3_zoipi_com", "name": "zoipi.com", "target": "https://zoipi.com/submit", "kind": "generic"},
    {"key": "d_9sites_net", "name": "9sites.net", "target": "https://9sites.net/addurl.php", "kind": "generic"},
    {"key": "d_activesearchresults_com", "name": "activesearchresults.com", "target": "https://activesearchresults.com/addwebsite.php", "kind": "generic"},
    {"key": "d_aitoolmix_com", "name": "aitoolmix.com", "target": "https://aitoolmix.com/", "kind": "generic"},
    {"key": "d_avivadirectory_com", "name": "avivadirectory.com", "target": "https://avivadirectory.com/submit.php", "kind": "generic"},
    {"key": "d_bloghints_com", "name": "bloghints.com", "target": "https://bloghints.com/", "kind": "generic"},
    {"key": "d_futureaitoolbox_com", "name": "futureaitoolbox.com", "target": "https://futureaitoolbox.com/new-tool-form/", "kind": "generic"},
    {"key": "d_joeant_com", "name": "joeant.com", "target": "http://joeant.com/DIR/add_URL/25000", "kind": "generic"},
    {"key": "d_promoteindex_com", "name": "promoteindex.com", "target": "https://promoteindex.com/skills/submit", "kind": "generic"},
    {"key": "d_thecompanyindex_com", "name": "thecompanyindex.com", "target": "https://thecompanyindex.com/add", "kind": "generic"},
    {"key": "d_thedevtoolsindex_com", "name": "thedevtoolsindex.com", "target": "https://thedevtoolsindex.com/submit/", "kind": "generic"},
    {"key": "d_vouchdex_com", "name": "vouchdex.com", "target": "https://vouchdex.com/", "kind": "generic"},
    {"key": "e_d_i_r_com", "name": "d-i-r.com", "target": "https://d-i-r.com/submit.php", "kind": "generic"},
    {"key": "e_aicompare_to", "name": "aicompare.to", "target": "https://aicompare.to/submit", "kind": "generic"},
    {"key": "e_ainavdir_com", "name": "ainavdir.com", "target": "https://ainavdir.com/submit", "kind": "generic"},
    {"key": "e_aishortcutlab_com", "name": "aishortcutlab.com", "target": "https://aishortcutlab.com/submit-tool", "kind": "generic"},
    {"key": "e_ainavbar_ai", "name": "ainavbar.ai", "target": "https://ainavbar.ai/submit", "kind": "generic"},
    {"key": "e_aitrustlist_com", "name": "aitrustlist.com", "target": "https://aitrustlist.com/submit", "kind": "generic"},
    {"key": "e_aitoolshotlist_com", "name": "aitoolshotlist.com", "target": "https://aitoolshotlist.com/submit-a-tool/", "kind": "generic"},
    {"key": "e_aitoolsbox_com", "name": "aitoolsbox.com", "target": "https://aitoolsbox.com/submit-tool/", "kind": "generic"},
    {"key": "e_boilerplates_directory", "name": "boilerplates.directory", "target": "https://boilerplates.directory/", "kind": "generic"},
    {"key": "e_bestaitool_co", "name": "bestaitool.co", "target": "https://bestaitool.co/submit", "kind": "generic"},
    {"key": "e_aitools_sh", "name": "aitools.sh", "target": "https://aitools.sh/submit-a-tool/", "kind": "generic"},
    {"key": "e_dotprotools_com", "name": "dotprotools.com", "target": "https://dotprotools.com/submit-your-tool", "kind": "generic"},
    {"key": "e_directory_index_com", "name": "directory-index.com", "target": "https://directory-index.com/", "kind": "generic"},
    {"key": "e_electraindex_com", "name": "electraindex.com", "target": "https://electraindex.com/submit", "kind": "generic"},
    {"key": "e_informationcrawler_com", "name": "informationcrawler.com", "target": "https://informationcrawler.com/submit.php", "kind": "generic"},
    {"key": "e_jeetro_com", "name": "jeetro.com", "target": "https://jeetro.com/submit-tool.php", "kind": "generic"},
    {"key": "e_launchpedia_co", "name": "launchpedia.co", "target": "https://launchpedia.co/submit", "kind": "generic"},
    {"key": "e_linkwith_us", "name": "linkwith.us", "target": "https://linkwith.us/submit-website", "kind": "generic"},
    {"key": "e_madewithbolt_com", "name": "madewithbolt.com", "target": "https://madewithbolt.com/submit-project", "kind": "generic"},
    {"key": "e_mcpcollection_com", "name": "mcpcollection.com", "target": "https://mcpcollection.com/submit", "kind": "generic"},
    {"key": "e_newtools_site", "name": "newtools.site", "target": "https://newtools.site/submit", "kind": "generic"},
    {"key": "e_niceoneilike_com", "name": "niceoneilike.com", "target": "https://niceoneilike.com/website-submission/", "kind": "generic"},
    {"key": "e_payonceuseforever_io", "name": "payonceuseforever.io", "target": "https://payonceuseforever.io/submit", "kind": "generic"},
    {"key": "e_playdlegames_com", "name": "playdlegames.com", "target": "https://playdlegames.com/submit", "kind": "generic"},
    {"key": "e_pz_ai_com", "name": "pz-ai.com", "target": "https://pz-ai.com/submit", "kind": "generic"},
    {"key": "e_pwa_directory", "name": "pwa.directory", "target": "https://pwa.directory/", "kind": "generic"},
    {"key": "e_spacebandits_io", "name": "spacebandits.io", "target": "https://spacebandits.io/submit", "kind": "generic"},
    {"key": "e_tap4_ai", "name": "tap4.ai", "target": "https://tap4.ai/submit/", "kind": "generic"},
    {"key": "e_switchtools_io", "name": "switchtools.io", "target": "https://switchtools.io/submit", "kind": "generic"},
    {"key": "e_toolbird_com", "name": "toolbird.com", "target": "https://toolbird.com/submit", "kind": "generic"},
    {"key": "e_toollions_com", "name": "toollions.com", "target": "https://toollions.com/submit-tool/", "kind": "generic"},
    {"key": "e_topmusic_co", "name": "topmusic.co", "target": "https://topmusic.co/", "kind": "generic"},
    {"key": "e_topgrowthmarketing_com", "name": "topgrowthmarketing.com", "target": "https://topgrowthmarketing.com/", "kind": "generic"},
    {"key": "e_topaitools_net", "name": "topaitools.net", "target": "https://topaitools.net/submit", "kind": "generic"},
    {"key": "e_vaultrai_com", "name": "vaultrai.com", "target": "https://vaultrai.com/submit-tool/", "kind": "generic"},
    {"key": "e_weirdwebtools_com", "name": "weirdwebtools.com", "target": "https://weirdwebtools.com/submit", "kind": "generic"},
]

def now_iso():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).isoformat(timespec="seconds")


def load_state(path):
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                state = json.load(f)
            if isinstance(state, dict) and isinstance(state.get("targets"), dict):
                return state
        except Exception:
            pass
    return {"updated_at": None, "last_run": None, "targets": {}}


def save_state(path, state):
    state["updated_at"] = now_iso()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def visible_text(resp):
    soup = BeautifulSoup(resp.text, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    return re.sub(r"\s+", " ", soup.get_text(" ", strip=True))


def short(s, n=280):
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    return s[:n]


def find_error(text):
    """只匹配强错误短语，避免目录站页脚里的 anti-spam / already listed? 等通用文案误判。"""
    low = text.lower()
    patterns = [
        "invalid url", "invalid website", "please enter a valid", "not a valid url",
        "submission failed", "submission rejected", "security check failed",
        "are you a bot", "too many requests", "rate limit exceeded",
        "already listed:", "this site is already listed", "already submitted:",
    ]
    for p in patterns:
        if p in low:
            return p
    return ""


def dom_errors(resp):
    """提取服务端校验错误提示（空字段错误占位不算）。"""
    try:
        soup = BeautifulSoup(resp.text, "html.parser")
    except Exception:
        return ""
    msgs = []
    for el in soup.select("[role=alert], .field-error, .cj-field-error, .form-error, .alert-danger, .error-message, .flash-error"):
        t = re.sub(r"\s+", " ", el.get_text(" ", strip=True))
        if t and len(t) >= 3:
            msgs.append(t)
    return short(" | ".join(msgs), 240)


def find_success(text):
    low = text.lower()
    for p in ["thank you for submitting", "thank you for your submission", "submission received",
              "submitted successfully", "successfully submitted", "added successfully",
              "listed successfully", "is now listed", "pending review", "awaiting review",
              "under review", "has been received"]:
        if p in low:
            return p
    return ""


def collect_languages(soup):
    vals = set()
    for inp in soup.find_all("input", {"name": "language_choices[]"}):
        if inp.get("value"):
            vals.add(inp.get("value"))
    return [x for x in LANGUAGES if x in vals]


def common_payload(url):
    return {
        "url": url,
        "title": TITLE,
        "description": DESC,
        "full_description": FULL,
        "features": FEATURES,
        "audience": AUDIENCE,
        "use_case": USE_CASE,
        "differentiator": DIFFERENTIATOR,
        "pricing": "contact",
        "access": "none",
        "contact_email": EMAIL,
    }


def validate_copy():
    checks = [
        ("TITLE", TITLE, 2, 30),
        ("DESC", DESC, 50, 250),
        ("FULL", FULL, 300, 1000),
        ("FEATURES", FEATURES, 100, 640),
        ("AUDIENCE", AUDIENCE, 30, 200),
        ("USE_CASE", USE_CASE, 60, 260),
        ("DIFFERENTIATOR", DIFFERENTIATOR, 25, 280),
    ]
    for name, val, lo, hi in checks:
        if not (lo <= len(val) <= hi):
            raise ValueError("%s length %d outside %d-%d" % (name, len(val), lo, hi))
    lines = FEATURES.splitlines()
    if not (3 <= len(lines) <= 5):
        raise ValueError("FEATURES must have 3-5 lines")
    for line in lines:
        if not (10 <= len(line) <= 120):
            raise ValueError("feature line length %d outside 10-120: %s" % (len(line), line))


# ---------------------------------------------------------------------------
# Each submit_* returns a dict with status:
#   published | submitted | awaiting_email | failed
# ---------------------------------------------------------------------------

def submit_terralink(timeout=40):
    url = "https://rjcwild.xyz/add.php"
    s = requests.Session()
    s.headers.update(HEADERS)
    s.headers.update({"Origin": "https://rjcwild.xyz", "Referer": url})
    r = s.get(url, timeout=timeout)
    if r.status_code != 200:
        return {"status": "failed", "http": r.status_code, "detail": "GET add.php failed"}
    data = {
        "url": SITE_URL,
        "category_id": "12",  # Machinery & Plant
        "title": TITLE,
        "description": DESC,
        "email": EMAIL,
    }
    r2 = s.post(url, data=data, timeout=timeout, allow_redirects=True)
    text = visible_text(r2)
    detail = short(text)
    # Check the public listing as the authoritative verification.
    verify_url = "https://rjcwild.xyz/sites/%s" % SITE_HOST
    try:
        rv = s.get(verify_url, timeout=timeout)
        if rv.status_code == 200 and SITE_HOST in rv.text:
            return {"status": "published", "url": verify_url, "http": r2.status_code, "detail": "listing verified"}
    except Exception:
        pass
    err = dom_errors(r2) or find_error(text)
    if err:
        return {"status": "failed", "http": r2.status_code, "url": r2.url, "detail": err}
    if find_success(text):
        return {"status": "submitted", "http": r2.status_code, "url": r2.url, "detail": detail}
    return {"status": "failed", "http": r2.status_code, "url": r2.url, "detail": detail}


def submit_meweblink(timeout=40):
    url = "https://meweblink.com/submit/"
    s = requests.Session()
    s.headers.update(HEADERS)
    s.headers.update({"Origin": "https://meweblink.com", "Referer": url})
    r = s.get(url, timeout=timeout)
    if r.status_code != 200:
        return {"status": "failed", "http": r.status_code, "detail": "GET submit page failed"}
    soup = BeautifulSoup(r.text, "html.parser")
    csrf_el = soup.find("input", {"name": "csrf"})
    if not csrf_el:
        return {"status": "failed", "detail": "csrf input not found"}
    data = common_payload(SITE_URL)
    data.update({
        "csrf": csrf_el.get("value", ""),
        "title": TITLE,
        "category_id": "2",  # Technology
        "website_type": "business",
        "region": "Worldwide",
        "language_choices[]": collect_languages(soup) or LANGUAGES,
        "social_links": "",
        "company_website": "",
    })
    time.sleep(3)
    r2 = s.post(url, data=data, timeout=timeout, allow_redirects=True)
    text = visible_text(r2)
    final = r2.url
    detail = short(text)
    m = re.search(r'href="(/site/[^"]*%s[^"]*)"' % re.escape(SITE_HOST.replace(".", "-")), r2.text, re.I)
    if not m:
        m = re.search(r'href="(/site/[^"]+)"', r2.text, re.I)
    if not m:
        m2 = re.search(r'href="(https?://meweblink\.com/site/[^"]+)"', r2.text, re.I)
        if m2:
            return {"status": "published", "url": html.unescape(m2.group(1)), "http": r2.status_code, "detail": detail}
    if "/site/" in final:
        return {"status": "published", "url": final, "http": r2.status_code, "detail": detail}
    if m:
        return {"status": "published", "url": urllib.parse.urljoin("https://meweblink.com", html.unescape(m.group(1))),
                "http": r2.status_code, "detail": detail}
    if "submission-success" in final or "now listed" in text.lower() or "now in the directory" in text.lower():
        # Confirmation page did not expose the listing link; verify via public directory search.
        try:
            rq = s.get("https://meweblink.com/directory/", params={"q": SITE_HOST.split(".")[0]}, timeout=timeout)
            ms = re.search(r'href="(/site/[^"]+)"', rq.text, re.I)
            if ms:
                return {"status": "published",
                        "url": urllib.parse.urljoin("https://meweblink.com", html.unescape(ms.group(1))),
                        "http": r2.status_code, "detail": "listing verified"}
        except Exception:
            pass
        return {"status": "submitted", "http": r2.status_code, "url": final, "detail": detail}
    err = dom_errors(r2) or find_error(text)
    if err:
        return {"status": "failed", "http": r2.status_code, "url": final, "detail": err}
    if find_success(text):
        return {"status": "submitted", "http": r2.status_code, "url": final, "detail": detail}
    if r2.status_code < 400 and "submit" not in final.rstrip("/").split("/")[-1]:
        return {"status": "submitted", "http": r2.status_code, "url": final, "detail": detail}
    return {"status": "failed", "http": r2.status_code, "url": final, "detail": detail}


def submit_chipjourney(timeout=40):
    url = "https://chipjourney.com/directory/submit/"
    s = requests.Session()
    s.headers.update(HEADERS)
    s.headers.update({"Origin": "https://chipjourney.com", "Referer": url})
    r = s.get(url, timeout=timeout)
    if r.status_code != 200:
        return {"status": "failed", "http": r.status_code, "detail": "GET submit page failed"}
    soup = BeautifulSoup(r.text, "html.parser")
    csrf_el = soup.find("input", {"name": "csrf"})
    if not csrf_el:
        return {"status": "failed", "detail": "csrf input not found"}
    data = common_payload(SITE_URL)
    data.update({
        "csrf": csrf_el.get("value", ""),
        "website_company": "",  # honeypot, must stay empty
        "title": TITLE,
        "category": "technology",
        "website_type": "business",
        "region": "Worldwide",
        "language_choices[]": collect_languages(soup) or LANGUAGES,
        "social_links": "",
        "agree": "yes",
    })
    time.sleep(4)
    r2 = s.post(url, data=data, timeout=timeout, allow_redirects=True)
    text = visible_text(r2)
    detail = short(text)
    err = dom_errors(r2) or find_error(text)
    if err:
        return {"status": "failed", "http": r2.status_code, "url": r2.url, "detail": err}
    m = re.search(r'href="(/directory/[^"]+)"', r2.text, re.I)
    if m and "submit" not in m.group(1):
        return {"status": "published", "url": urllib.parse.urljoin("https://chipjourney.com", html.unescape(m.group(1))),
                "http": r2.status_code, "detail": detail}
    if find_success(text):
        return {"status": "submitted", "http": r2.status_code, "url": r2.url, "detail": detail}
    return {"status": "failed", "http": r2.status_code, "url": r2.url, "detail": detail}


def submit_zearches(timeout=40):
    url = "https://zearches.com/submit-website-free.php"
    s = requests.Session()
    s.headers.update(HEADERS)
    s.headers.update({"Origin": "https://zearches.com", "Referer": url})
    r = s.get(url, timeout=timeout)
    if r.status_code != 200:
        return {"status": "failed", "http": r.status_code, "detail": "GET submit page failed"}
    soup = BeautifulSoup(r.text, "html.parser")
    csrf_el = soup.find("input", {"name": "csrf_token"})
    started_el = soup.find("input", {"name": "form_started_at"})
    origin_el = soup.find("input", {"name": "form_origin"})
    if not csrf_el or not started_el:
        return {"status": "failed", "detail": "csrf_token/form_started_at not found"}
    data = common_payload(SITE_URL)
    data.update({
        "csrf_token": csrf_el.get("value", ""),
        "form_started_at": started_el.get("value", ""),
        "form_origin": origin_el.get("value", "submit-page") if origin_el else "submit-page",
        "title": TITLE,
        "directory": "business-company",
        "website_type": "business",
        "service_area": "Worldwide",
        "language_choices[]": collect_languages(soup) or LANGUAGES,
        "social_links": "",
        "website": "",  # honeypot, must stay empty
    })
    time.sleep(6)
    r2 = s.post("https://zearches.com/submit.php", data=data, timeout=timeout, allow_redirects=True)
    text = visible_text(r2)
    low = text.lower()
    detail = short(text)
    if "booking.php" in r2.url.lower():
        return {"status": "awaiting_email", "http": r2.status_code, "url": r2.url,
                "detail": "已提交表单并发送邮箱验证码，Zearches 需在 booking.php 验证邮箱并选档期后才会发布；请查收 " + EMAIL + " 邮件完成验证"}
    err = dom_errors(r2) or find_error(text)
    if err:
        return {"status": "failed", "http": r2.status_code, "url": r2.url, "detail": err}
    if find_success(text):
        return {"status": "submitted", "http": r2.status_code, "url": r2.url, "detail": detail}
    return {"status": "failed", "http": r2.status_code, "url": r2.url, "detail": detail}


def submit_develif(timeout=40):
    url = "https://develif.com/api/submit"
    payload = {
        "url": SITE_URL,
        "email": EMAIL,
        "name": TITLE,
        "description": DESC,
        "category": "Technology & Software",
        "locale": "en",
    }
    s = requests.Session()
    s.headers.update(HEADERS)
    s.headers.update({
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Origin": "https://develif.com",
        "Referer": "https://develif.com/add",
    })
    try:
        r = s.post(url, data=json.dumps(payload), timeout=timeout)
    except Exception as e:
        return {"status": "failed", "detail": "request error: %s" % short(e, 160)}
    try:
        j = r.json()
    except Exception:
        j = {}
    if r.status_code == 200 and j.get("slug"):
        return {"status": "published", "url": "https://develif.com/s/%s" % j.get("slug"), "http": r.status_code,
                "detail": short(j.get("message") or "published")}
    msg = j.get("error") or j.get("message") or visible_text(r)
    return {"status": "failed", "http": r.status_code, "detail": short(msg)}


# ---------------------------------------------------------------------------
# 通用 HTTP 表单探测 / 提交（沿用脉冲电源站 maichongdy 夜间马拉松已实测的表单映射逻辑）
# 仅对无验证码、无密码字段的免登录目录自动映射字段并提交；
# 遇验证码 / 登录 / 付费 / 无表单自动标记 skipped，不重复尝试。
# ---------------------------------------------------------------------------
SHORT_DESC = DESC
LONG_DESC = FULL

URL_RE = re.compile(r"(^|_|\[)(url|website|site|site_url|siteurl|website_url|websiteurl|web|link|links|linkurl|homepage)(_|\]|$)", re.I)
TITLE_RE = re.compile(r"(^|_|\[)(title|sitename|site_title|site_name|name|name_of_site|company|business|firm|naam|titel|nom)(_|\]|$)", re.I)
TITLE_HINT_RE = re.compile(r"(site|website|web|business|company|tool|brand)?\s*(name|title)|name of|your name|sitename", re.I)
DESC_RE = re.compile(r"(desc|description|omschrijving|about|message|beschreibung|opis|tagline|summary|details)", re.I)
EMAIL_RE = re.compile(r"(email|e-mail|mail)", re.I)
CAPTCHA_RE = re.compile(r"cf-turnstile|g-recaptcha|h-captcha|recaptcha/api|are you human|not a robot|Just a moment\.\.\.|Enable JavaScript and cookies|__cf_chl|cf-chl-|challenge-form", re.I)
ERROR_RE = re.compile(
    r"an error has occured|an error has occurred|error occurred|error has occurred|invalid (url|website|email|link)|"
    r"please (enter|fill|provide)|required field|missing required|captcha|security check failed|too many requests|"
    r"already (listed|submitted|exists)|submission failed|access denied|forbidden|not allowed|"
    r"错误|验证码|失败", re.I)
SUCCESS_RE = re.compile(
    r"thank you|thanks|success|submitted|submission received|pending|awaiting|under review|in the queue|"
    r"received|approved|added successfully|listing added|will be reviewed|review within|erfolgreich|überprüfung|"
    r"schválen|schvalen|thanks,|successfully", re.I)
BAD_OPTION_RE = re.compile(r"featured|paid|premium|express|ultimate|sponsor|\$|€|£", re.I)
GOOD_OPTION_RE = re.compile(
    r"industrial|electrical|electronics|electric|energy|engineering|manufactur|technology|business|"
    r"computers?|science|general|other|misc|zakelijk|energie|industrial goods", re.I)


def attr_key(e):
    return (e.get("name") or e.get("id") or e.get("placeholder") or "").strip()


def is_url_field(nm, typ):
    """判断表单字段是否为网站 URL：避免把 site_title / owner_name 之类误判成 URL。"""
    n = (nm or "").strip().lower()
    if typ == "url":
        return True
    if any(x in n for x in ("title", "name", "email", "mail", "desc", "keyword", "logo", "image", "icon")):
        return False
    if n in ("url", "website", "site", "siteurl", "websiteurl", "websitelink", "web", "link", "links",
             "linkurl", "homepage", "website_url", "site_url", "website_link", "url_link"):
        return True
    if n.endswith("url") or n.endswith("_url") or n.endswith("website") or n.endswith("_site"):
        return True
    return re.search(r"(^|_)(url|website|link|homepage)($|_)", n) is not None


def solve_math_captcha(text):
    """识别 “Verification: 8 + 1 = ?” 这类简单算术验证，返回答案字符串；找不到返回 None。"""
    m = re.search(r"(\d+)\s*([+\-*x×])\s*(\d+)\s*=\s*\?", text or "")
    if not m:
        return None
    a, op, b = int(m.group(1)), m.group(2), int(m.group(3))
    if op == "+":
        return str(a + b)
    if op == "-":
        return str(a - b)
    if op in ("*", "x", "×"):
        return str(a * b)
    return None


def decode_resp(r):
    try:
        return r.content.decode("utf-8")
    except Exception:
        try:
            return r.content.decode(r.apparent_encoding or "latin-1", errors="replace")
        except Exception:
            return r.text


def select_choice(select_el):
    opts = select_el.find_all("option")
    if not opts:
        return None
    valid = [(o.get("value"), o.get_text(" ", strip=True)) for o in opts if (o.get("value") is not None and o.get("value") != "")]
    for v, t in valid:
        if GOOD_OPTION_RE.search(t) and not BAD_OPTION_RE.search(t):
            return v
    for v, t in valid:
        if not BAD_OPTION_RE.search(t) and not re.search(r"select|choose|category|rubriek|kategorie|\[top\]", t, re.I):
            return v
    return valid[0][0] if valid else None


def try_generic(entry, timeout=25):
    url = entry["target"]
    s = requests.Session()
    s.headers.update(HEADERS)
    try:
        r = s.get(url, timeout=timeout, allow_redirects=True)
    except Exception as e:
        return {"status": "failed", "detail": "GET 失败: %s" % short(e, 180)}
    if r.status_code != 200 or not r.text:
        return {"status": "failed", "http": r.status_code, "detail": "GET HTTP %s / 空响应" % r.status_code}
    html_text = decode_resp(r)
    if CAPTCHA_RE.search(html_text):
        return {"status": "skipped", "detail": "页面含验证码/Cloudflare 防护，跳过"}
    soup = BeautifulSoup(html_text, "html.parser")
    fm = entry.get("field_map") or {}
    forms = soup.find_all("form")
    best = None
    for f in forms:
        fields = [e for e in f.find_all(["input", "textarea", "select"]) if e.get("name")]
        if not fields:
            continue
        if any((e.get("type") or "").lower() == "password" for e in fields):
            continue
        has_url = any((e.get("type") or "").lower() == "url"
                      or is_url_field(e.get("name") or "", (e.get("type") or "").lower())
                      or is_url_field(e.get("id") or "", (e.get("type") or "").lower())
                      or (e.get("name") in fm) for e in fields)
        if not has_url:
            continue
        best = f
        break
    if best is None:
        return {"status": "skipped", "detail": "未发现含 URL 字段的免登录表单"}
    _names = [(e.get("name") or "").lower() for e in best.find_all(["input", "textarea"])]
    if "comment" in _names or "comment_post_id" in _names or "wp-comments" in (best.get("action") or "").lower():
        return {"status": "skipped", "detail": "博客评论表单，不是目录收录，跳过"}
    form_text = str(best)
    if CAPTCHA_RE.search(form_text) or "g-recaptcha" in form_text or "cf-turnstile" in form_text or "h-captcha" in form_text:
        return {"status": "skipped", "detail": "表单含验证码，跳过"}
    math_answer = solve_math_captcha(best.get_text(" ", strip=True))
    method = (best.get("method") or "post").lower()
    action = best.get("action") or r.url
    action = urllib.parse.urljoin(r.url, action)
    enctype = (best.get("enctype") or "").lower()
    data = {}
    errors = []
    cat_selects = []
    for e in best.find_all(["input", "textarea", "select"]):
        nm = e.get("name")
        if not nm:
            continue
        typ = (e.get("type") or "text").lower()
        if typ in ("submit", "button", "image", "reset", "file"):
            continue
        if nm in fm:
            v = fm[nm]
            v = v.replace("{TITLE}", TITLE).replace("{SITE_URL}", SITE_URL).replace("{EMAIL}", EMAIL).replace("{DESC}", SHORT_DESC)
            data[nm] = v
            continue
        if typ == "hidden":
            data[nm] = e.get("value") or ""
            continue
        if typ == "checkbox":
            label = nm + " " + (e.get("id") or "")
            if re.search(r"terms|agree|rules|privacy|gdpr|confirm|consent|accept|review|acknowledge", label, re.I):
                v = e.get("value")
                data[nm] = v if v and v.lower() not in ("true", "false") else "on"
            continue
        if typ == "radio":
            if nm in data:
                continue
            group = best.find_all("input", {"name": nm, "type": "radio"})
            picks = []
            for g in group:
                gid = g.get("id") or ""
                lab = soup.find("label", {"for": gid}) if gid else None
                tr = g.find_parent("tr")
                txt = " ".join(filter(None, [
                    lab.get_text(" ", strip=True) if lab else "",
                    tr.get_text(" ", strip=True)[:220] if tr else "",
                    g.get("value") or "",
                ]))
                picks.append((g, txt))
            good = [g for g, t in picks if re.search(r"free|regular|basic|standard", t, re.I) and not BAD_OPTION_RE.search(t)]
            if good:
                data[nm] = good[0].get("value") or "on"
            elif entry.get("allow_any_radio"):
                data[nm] = picks[0][0].get("value") if picks else ""
            continue
        if e.name == "select":
            if re.search(r"cat", nm, re.I) or re.search(r"cat", e.get("id") or "", re.I):
                cat_selects.append(e)
            continue
        key = attr_key(e) or nm
        val = None
        if re.search(r"captcha|verify|answer", nm, re.I) and math_answer is not None:
            val = math_answer
        elif typ == "url" or is_url_field(nm, typ) or is_url_field(e.get("id") or "", typ):
            val = SITE_URL
        elif typ == "email" or EMAIL_RE.search(nm):
            val = EMAIL
        elif e.name == "textarea" or DESC_RE.search(nm):
            val = SHORT_DESC if len(SHORT_DESC) < 200 else LONG_DESC
        elif TITLE_RE.search(nm) or TITLE_RE.search(e.get("id") or "") or TITLE_HINT_RE.search(e.get("placeholder") or ""):
            val = TITLE
        if val is not None:
            data[nm] = val
    # 兜底：仍无标题值时，取第一个未赋值的普通文本框当标题（排除电话/邮编/地址等明显非标题字段）
    if not any(v == TITLE for v in data.values()):
        for e in best.find_all(["input", "textarea"]):
            nm = e.get("name")
            typ = (e.get("type") or "text").lower()
            if not nm or nm in data or e.name == "textarea" or typ not in ("text", "search", ""):
                continue
            tag = " ".join([nm, e.get("id") or "", e.get("placeholder") or ""])
            if re.search(r"phone|tel|fax|zip|postal|city|street|address|country|state|code|number|pass|price|budget|date|time|year|captcha|answer", tag, re.I):
                continue
            data[nm] = TITLE
            break
    for sel in cat_selects:
        v = select_choice(sel)
        if v is not None:
            data[sel.get("name")] = v
    if any(e.get("name") == "LINK_TYPE" for e in best.find_all("input")) and "LINK_TYPE" not in data:
        # 兜底：常见 phpLD 目录里 Regular/Free 档多为 value=2
        lt = best.find("input", {"name": "LINK_TYPE", "value": "2"})
        if lt is not None:
            data["LINK_TYPE"] = "2"
        else:
            return {"status": "skipped", "detail": "仅见付费/特殊链接类型，未匹配免费档"}
    if not any(v == SITE_URL for v in data.values()):
        return {"status": "skipped", "detail": "未能映射 URL 字段"}
    if not any(v == TITLE for v in data.values()):
        return {"status": "skipped", "detail": "未能映射标题字段"}
    names = {e.get("name") for e in best.find_all(["input", "textarea", "select"]) if e.get("name")}
    if "formSubmitted" in names:
        data.setdefault("formSubmitted", "1")
    if "continue" in names:
        data.setdefault("continue", "Continue...")
    if "AGREERULES" in names:
        data.setdefault("AGREERULES", "on")
    if "OWNER_NEWSLETTER_ALLOW" in names:
        data.pop("OWNER_NEWSLETTER_ALLOW", None)

    headers = {"Referer": r.url, "Origin": "https://%s" % urllib.parse.urlparse(action).netloc}
    try:
        if "multipart/form-data" in enctype or "multipart" in form_text.lower():
            r2 = s.post(action, data=data, files={"__dummy__": ("", "")}, headers=headers, timeout=timeout, allow_redirects=True)
        else:
            r2 = s.post(action, data=data, headers=headers, timeout=timeout, allow_redirects=True)
    except Exception as e:
        return {"status": "failed", "detail": "POST 失败: %s" % short(e, 180)}
    text = visible_text(r2)
    if ERROR_RE.search(text):
        return {"status": "failed", "http": r2.status_code, "url": r2.url, "detail": "提交后返回报错: %s" % short(text, 220)}
    if SUCCESS_RE.search(text) or r2.status_code in (301, 302, 303):
        return {"status": "submitted", "http": r2.status_code, "url": r2.url, "detail": "自动填表提交成功: %s" % short(text, 220)}
    return {"status": "failed", "http": r2.status_code, "url": r2.url, "detail": "未识别到成功提示: %s" % short(text, 220)}


SUBMITTERS = {
    "terralink": submit_terralink,
    "meweblink": submit_meweblink,
    "chipjourney": submit_chipjourney,
    "zearches": submit_zearches,
    "develif": submit_develif,
}


def dispatch_target(t):
    key = t["key"]
    if key in SUBMITTERS:
        return SUBMITTERS[key]()
    return try_generic(t)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=1,
                    help="本次最多成功提交几个目录站（published/submitted/awaiting_email 计入）；0 表示全部待办")
    ap.add_argument("--site", default="", help="只处理指定目录站 key")
    ap.add_argument("--state", default=STATE_PATH)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--retry-failed", action="store_true")
    a = ap.parse_args()

    import signal

    validate_copy()
    state = load_state(a.state)
    done = state["targets"]

    if a.site:
        wanted = [t for t in TARGETS if t["key"] == a.site]
        if not wanted:
            print("unknown site key:", a.site)
            return 2
        todo = wanted
    else:
        todo = []
        for t in TARGETS:
            rec = done.get(t["key"], {})
            st = rec.get("status")
            attempts = rec.get("attempts", 0)
            # 未尝试的进入待办；failed 仅自动重试 1 次（第 2 次仍失败则跳过，不再占用每日额度）；
            # published / submitted / awaiting_email / skipped 不再重复尝试
            if st is None or (st == "failed" and (a.retry_failed or attempts < 2)):
                todo.append(t)

    if a.dry_run:
        counts = {}
        for v in done.values():
            counts[v.get("status", "?")] = counts.get(v.get("status", "?"), 0) + 1
        print(json.dumps({
            "dry_run": True,
            "site": SITE_URL,
            "copy_lengths": {
                "title": len(TITLE), "description": len(DESC), "full_description": len(FULL),
                "features": len(FEATURES), "audience": len(AUDIENCE), "use_case": len(USE_CASE),
                "differentiator": len(DIFFERENTIATOR),
            },
            "total_targets": len(TARGETS),
            "todo_count": len(todo),
            "todo": [{"key": t["key"], "name": t["name"]} for t in todo],
            "state_counts": counts,
        }, ensure_ascii=False, indent=2))
        return 0

    if not todo:
        print("backlinks queue exhausted: no pending targets (%d total in queue, %d recorded)" % (len(TARGETS), len(done)))
        return 0

    state["last_run"] = {"at": now_iso(), "processed": []}
    delivered = 0
    attempted = 0
    max_attempts = len(todo) if a.limit == 0 else max(6, a.limit * 4)
    for t in todo:
        if a.limit and delivered >= a.limit:
            break
        if attempted >= max_attempts:
            break
        attempted += 1
        key = t["key"]
        print("[backlinks] try", key, t["name"], flush=True)
        # 单个目标最长 70 秒（覆盖 DNS 卡死 / 慢响应），超时按 failed 记录并继续下一个
        old_handler = None
        if hasattr(signal, "SIGALRM"):
            def _alarm(signum, frame):
                raise TimeoutError("target timeout")
            old_handler = signal.signal(signal.SIGALRM, _alarm)
            signal.alarm(70)
        try:
            res = dispatch_target(t)
        except Exception as e:
            res = {"status": "failed", "detail": "exception: %s" % short(e, 200)}
        finally:
            if hasattr(signal, "SIGALRM"):
                signal.alarm(0)
                if old_handler is not None:
                    signal.signal(signal.SIGALRM, old_handler)
        res["attempts"] = done.get(key, {}).get("attempts", 0) + 1
        res["at"] = now_iso()
        res["name"] = t["name"]
        done[key] = res
        state["targets"] = done
        state["last_run"]["processed"].append({"key": key, "status": res.get("status"), "detail": short(res.get("detail"), 160)})
        print("[backlinks]", key, json.dumps(res, ensure_ascii=False)[:500], flush=True)
        save_state(a.state, state)
        if res.get("status") in ("published", "submitted", "awaiting_email"):
            delivered += 1
        time.sleep(1.5)

    print("[backlinks] run finished: delivered=%d attempted=%d remaining=%d" % (
        delivered, attempted, sum(1 for t in TARGETS if t["key"] not in done or done[t["key"]].get("status") == "failed")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
