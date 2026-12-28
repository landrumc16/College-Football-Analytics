"""Advertising is prepared but not active: no ad code ships, and the prepared code cannot touch football content."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AD_CODE = re.compile(r"adsbygoogle|googlesyndication|data-ad-client|data-ad-slot|googletagservices")


def test_no_ad_code_ships_in_the_site_source_or_public_files():
    for base in ("web/src", "web/public"):
        for f in (ROOT / base).rglob("*"):
            if f.is_file() and f.suffix in {".ts", ".tsx", ".html", ".js", ".json", ".txt", ".css"}:
                assert not AD_CODE.search(f.read_text(errors="ignore")), f
    assert not AD_CODE.search((ROOT / "web/index.html").read_text())
    assert not (ROOT / "web/public/ads.txt").exists()


def test_the_build_cannot_include_the_prepared_folder():
    vite = (ROOT / "web/vite.config.ts").read_text()
    assert "../ads" not in vite and "ads/" not in vite
    tsconfig = (ROOT / "web/tsconfig.json").read_text()
    assert "../ads" not in tsconfig


def test_prepared_ads_txt_and_rules():
    assert (ROOT / "ads/ads.txt").read_text() == "google.com, pub-2940814737914585, DIRECT, f08c47fec0942fa0\n"
    loader = (ROOT / "ads/adsLoader.ts").read_text()
    assert "requestNonPersonalizedAds = 1" in loader and "collegefbanalytics.com" in loader
    placements = (ROOT / "ads/placements.ts").read_text()
    for forbidden in ("'table'", "'nav'", "'.scenario'", "'.prediction'", "'.market'", "'.offline'"):
        assert forbidden in placements

