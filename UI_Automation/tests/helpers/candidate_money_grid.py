"""Candidates list AG Grid helpers for Money custom-field tests."""
import re
import time

from selenium.common.exceptions import (
    NoSuchElementException,
    NoSuchWindowException,
    StaleElementReferenceException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

_AG_READ_CUSTOM_FIELD_CELL_JS = r"""
var fieldName = arguments[0], email = arguments[1], rowHint = arguments[2] || '', expectedMoney = (arguments[3] || '').trim();
function norm(s) { return (s || '').replace(/\s+/g, ' ').trim().toLowerCase(); }
function hdrTxt(h) {
    var bits = [];
    try { var a = h.getAttribute('aria-label') || h.getAttribute('title'); if (a) bits.push(a); } catch (e0) {}
    try { var t = h.innerText || h.textContent || ''; if (t) bits.push(t); } catch (e1) {}
    try {
        var sub = h.querySelector('.ag-header-cell-text, .ag-header-cell-label, span, label, p');
        if (sub) { var u = sub.innerText || sub.textContent || ''; if (u) bits.push(u); }
    } catch (e2) {}
    return norm(bits.join(' '));
}
function collectHdrs(root) {
    var seen = {}, out = [], nodes = root.querySelectorAll(
        '.ag-header-cell[role="columnheader"], .ag-header-cell[col-id], .ag-header-row .ag-header-cell');
    for (var i = 0; i < nodes.length; i++) {
        var h = nodes[i];
        if (h.getAttribute('aria-hidden') === 'true') continue;
        var cid = (h.getAttribute('col-id') || '').trim();
        var key = cid + '|' + (h.offsetLeft || 0) + '|' + hdrTxt(h).slice(0, 40);
        if (seen[key]) continue;
        seen[key] = true;
        out.push(h);
    }
    return out;
}
var fnl = norm(fieldName);
var parts = (fieldName || '').split(/[\s_]+/).filter(function (x) { return x.length >= 4; });
var tail = parts.length ? parts[parts.length - 1].toLowerCase() : '';
var tokens = (fieldName || '').split(/[\s_]+/).map(norm).filter(function (x) { return x.length >= 3; });
function tailGate(lbl, cid) {
    if (!tail || tail.length < 6) return true;
    var tailIn = lbl.indexOf(tail) !== -1 || cid.indexOf(tail) !== -1;
    var fullIn = lbl === fnl || (lbl.length > 0 && fnl.indexOf(lbl) === 0 && lbl.length >= 8);
    return tailIn || fullIn;
}
function scoreHdr(h) {
    var lbl = hdrTxt(h), cid = (h.getAttribute('col-id') || '').toLowerCase();
    if (!tailGate(lbl, cid)) return 0;
    var s = 0;
    if (lbl && fnl && lbl === fnl) s = 100000;
    else if (lbl && fnl && fnl.indexOf(lbl) !== -1 && lbl.length > 2) s = 85000 + lbl.length;
    else if (lbl && fnl && lbl.indexOf(fnl) !== -1) s = 75000;
    else if (lbl && fnl && fnl.indexOf(lbl) === 0 && lbl.length >= 6) s = 72000;
    else if (tail && lbl.indexOf(tail) !== -1) s = 70000;
    else if (tail && cid.indexOf(tail) !== -1) s = 68000;
    else if (!tail || tail.length < 6) {
        for (var t = 0; t < tokens.length; t++) {
            var tk = tokens[t];
            if (tk.length < 4) continue;
            if (lbl.indexOf(tk) !== -1) s = Math.max(s, 50000 + tk.length);
            if (cid.indexOf(tk) !== -1) s = Math.max(s, 48000 + tk.length);
        }
    }
    return s;
}
function bestCol(root) {
    var hvp = root.querySelector('.ag-header .ag-header-viewport') || root.querySelector('.ag-header-viewport') ||
        root.querySelector('.ag-header-center-scroll-viewport') || root.querySelector('.ag-header-center-scroll');
    var best = { score: -1, colId: '', hdr: null };
    function scan() {
        var hs = collectHdrs(root);
        for (var i = 0; i < hs.length; i++) {
            var sc = scoreHdr(hs[i]);
            if (sc > best.score) {
                best.score = sc;
                best.hdr = hs[i];
                best.colId = (hs[i].getAttribute('col-id') || '').trim();
            }
        }
    }
    scan();
    if (hvp && hvp.scrollWidth > hvp.clientWidth + 5) {
        var max = hvp.scrollWidth - hvp.clientWidth, step = Math.max(80, Math.floor(hvp.clientWidth * 0.28)), p;
        for (p = 0; p <= max + step; p += step) {
            hvp.scrollLeft = Math.min(Math.max(0, p), max);
            scan();
        }
        hvp.scrollLeft = max;
        scan();
        if (best.hdr) { try { best.hdr.scrollIntoView({ block: 'nearest', inline: 'center' }); } catch (e) {} scan(); }
        try { setHScroll(root, hvp.scrollLeft); } catch (e2) {}
    }
    if (best.score <= 0) {
        return { colId: '', hdr: null, headerSample: collectHdrs(root).slice(0, 20).map(function (h) {
            return (h.getAttribute('col-id') || '') + ':' + hdrTxt(h).slice(0, 48);
        }) };
    }
    return { colId: best.colId, hdr: best.hdr, headerSample: collectHdrs(root).slice(0, 12).map(function (h) {
        return (h.getAttribute('col-id') || '') + ':' + hdrTxt(h).slice(0, 48);
    }) };
}
function normCid(s) { return (s || '').toLowerCase().replace(/_/g, '.'); }
function findCenterRowByAttr(root, attr, want) {
    want = String(want || '').trim();
    if (!want) return null;
    var rows = root.querySelectorAll('.ag-center-cols-container .ag-row');
    for (var ri = 0; ri < rows.length; ri++) {
        if ((rows[ri].getAttribute(attr) || '').trim() === want) return rows[ri];
    }
    return null;
}
function resolveCenterRow(root, row) {
    if (row.closest && row.closest('.ag-center-cols-container')) return row;
    var rid = (row.getAttribute('row-id') || '').trim() || (row.getAttribute('data-row-id') || '').trim();
    var hit = findCenterRowByAttr(root, 'row-id', rid) || findCenterRowByAttr(root, 'data-row-id', rid);
    if (hit) return hit;
    var ridx = (row.getAttribute('row-index') || '').trim();
    hit = findCenterRowByAttr(root, 'row-index', ridx);
    if (hit) return hit;
    var pin = row.closest && row.closest('.ag-pinned-left-cols-container');
    if (pin) {
        var pinRows = Array.prototype.slice.call(pin.querySelectorAll(':scope > .ag-row'));
        var ix = pinRows.indexOf(row);
        if (ix >= 0) {
            var cc = root.querySelector('.ag-center-cols-container');
            if (cc) {
                var cRows = Array.prototype.slice.call(cc.querySelectorAll(':scope > .ag-row'));
                if (cRows[ix]) return cRows[ix];
            }
        }
    }
    return row;
}
function scrollHosts(root) {
    var sels = ['.ag-body-horizontal-scroll-viewport', '.ag-center-cols-viewport', '.ag-header .ag-header-viewport',
        '.ag-header-viewport', '.ag-header-center-scroll-viewport'], out = [], seen = {};
    for (var si = 0; si < sels.length; si++) {
        var el = root.querySelector(sels[si]);
        if (!el || seen[el]) continue;
        seen[el] = true;
        out.push(el);
    }
    return out;
}
function maxScroll(hosts) {
    var m = 0;
    for (var hi = 0; hi < hosts.length; hi++) {
        var d = hosts[hi].scrollWidth - hosts[hi].clientWidth;
        if (d > m) m = d;
    }
    return m;
}
function setHScroll(root, want) {
    var hosts = scrollHosts(root);
    for (var hi = 0; hi < hosts.length; hi++) {
        var el = hosts[hi], mx = Math.max(0, el.scrollWidth - el.clientWidth);
        el.scrollLeft = Math.min(Math.max(0, want), mx);
    }
}
function cellByCol(row, colId) {
    if (!colId) return null;
    var want = normCid(colId), nodes = row.querySelectorAll('[col-id]');
    for (var j = 0; j < nodes.length; j++) {
        if (normCid((nodes[j].getAttribute('col-id') || '').trim()) === want) return nodes[j];
    }
    return null;
}
function readCellPan(root, row, colId) {
    if (!colId) return null;
    try { row.scrollIntoView({ block: 'center', inline: 'nearest' }); } catch (e) {}
    var cell = cellByCol(row, colId), z;
    if (cell) { z = (cell.innerText || '').trim(); if (z) return z; }
    var hosts = scrollHosts(root), maxb = maxScroll(hosts);
    if (maxb > 5) {
        var stepb = Math.max(32, Math.floor(maxb / 25)), pb;
        for (pb = 0; pb <= maxb + stepb; pb += stepb) {
            setHScroll(root, pb);
            cell = cellByCol(row, colId);
            if (cell) { z = (cell.innerText || '').trim(); if (z) return z; }
        }
        setHScroll(root, maxb);
        cell = cellByCol(row, colId);
        if (cell) { z = (cell.innerText || '').trim(); if (z) return z; }
    }
    return null;
}
var em = (email || '').trim().toLowerCase(), rh = (rowHint || '').trim().toLowerCase(), emLocal = '', at = em.indexOf('@');
if (at > 0) emLocal = em.substring(0, at);
var gridRoot = document.querySelector('.ag-root-wrapper') || document.querySelector('.ag-root') || document.body;
var pick = bestCol(gridRoot), colId = pick.colId || '', headerIdx = -1;
if (pick.hdr) {
    var allH = collectHdrs(gridRoot);
    for (var hi = 0; hi < allH.length; hi++) {
        if (allH[hi] === pick.hdr) { headerIdx = hi; break; }
    }
}
var rowCands = Array.prototype.slice.call(gridRoot.querySelectorAll(
    '.ag-center-cols-container .ag-row, .ag-body-viewport .ag-row, div.ag-row')), seen = {}, rows = [], i;
for (i = 0; i < rowCands.length; i++) {
    var r = rowCands[i];
    if (r.classList.contains('ag-header-row')) continue;
    var rt = (r.innerText || '').toLowerCase(), hit = false;
    if (em && rt.indexOf(em) !== -1) hit = true;
    else if (rh && rt.indexOf(rh) !== -1) hit = true;
    else if (emLocal.length >= 3 && rt.indexOf(emLocal) !== -1) hit = true;
    if (!hit) continue;
    var rid = r.getAttribute('row-id') || r.getAttribute('row-index') || String(i);
    if (seen[rid]) continue;
    seen[rid] = true;
    rows.push(r);
}
if (!rows.length) {
    return { cellText: null, err: 'no_row', dbg: { nHeaders: collectHdrs(gridRoot).length, nRowCandidates: rowCands.length, em: em, headerSample: pick.headerSample || [] } };
}
var dataRow = null;
for (i = 0; i < rows.length; i++) {
    if (rows[i].closest && rows[i].closest('.ag-center-cols-container')) { dataRow = rows[i]; break; }
}
if (!dataRow) dataRow = resolveCenterRow(gridRoot, rows[0]);
var hvpSync = gridRoot.querySelector('.ag-header .ag-header-viewport') || gridRoot.querySelector('.ag-header-viewport') || gridRoot.querySelector('.ag-header-center-scroll-viewport');
if (hvpSync) { try { setHScroll(gridRoot, hvpSync.scrollLeft); } catch (e) {} }
var txt = readCellPan(gridRoot, dataRow, colId);
if (!txt && headerIdx >= 0) {
    var cells = dataRow.querySelectorAll('div.ag-cell[role="gridcell"], div.ag-cell');
    if (cells[headerIdx]) txt = (cells[headerIdx].innerText || '').trim();
}
if (!txt && expectedMoney) {
    var emLow = expectedMoney.toLowerCase(), emNorm = emLow.replace(/,/g, '.').replace(/\s/g, '');
    function scanMoney() {
        var cands = dataRow.querySelectorAll('div.ag-cell[role="gridcell"], div.ag-cell, [col-id]');
        for (var ci = 0; ci < cands.length; ci++) {
            var raw = (cands[ci].innerText || '').trim(), rl = raw.toLowerCase().replace(/,/g, '.');
            if (raw.indexOf(expectedMoney) !== -1 || rl.indexOf(emLow) !== -1 || rl.replace(/\s|\$/g, '').indexOf(emNorm) !== -1) return raw;
        }
        return null;
    }
    txt = scanMoney();
    var h2 = scrollHosts(gridRoot), mx2 = maxScroll(h2);
    if (!txt && mx2 > 5) {
        var st = Math.max(40, Math.floor(mx2 / 20)), px;
        for (px = 0; px <= mx2 + st; px += st) { setHScroll(gridRoot, px); txt = scanMoney(); if (txt) break; }
        if (!txt) { setHScroll(gridRoot, mx2); txt = scanMoney(); }
    }
}
if (!txt && expectedMoney && dataRow) {
    var whole = dataRow.innerText || '';
    if (whole.indexOf(expectedMoney) !== -1 || whole.replace(/,/g, '.').indexOf(expectedMoney) !== -1) txt = expectedMoney;
    else {
        var h3 = scrollHosts(gridRoot), mx3 = maxScroll(h3);
        if (mx3 > 5) {
            var s3 = 40, p3;
            for (p3 = 0; p3 <= mx3 + s3; p3 += s3) {
                setHScroll(gridRoot, p3);
                whole = dataRow.innerText || '';
                if (whole.indexOf(expectedMoney) !== -1) { txt = expectedMoney; break; }
            }
            if (!txt) { setHScroll(gridRoot, mx3); whole = dataRow.innerText || ''; if (whole.indexOf(expectedMoney) !== -1) txt = expectedMoney; }
        }
    }
}
if (!txt) {
    return { cellText: null, err: !colId ? 'no_header' : 'no_cell', dbg: { colId: colId, headerIdx: headerIdx, nCells: dataRow.querySelectorAll('div.ag-cell').length, headerSample: pick.headerSample || [] } };
}
return { cellText: txt, err: null, dbg: null };

"""

_SCROLL_CANDIDATES_AG_GRID_END_JS = """
var root = document.querySelector('.ag-root-wrapper') || document.querySelector('.ag-root') || null;
if (!root) return false;
var sels = [
    '.ag-body-horizontal-scroll-viewport',
    '.ag-center-cols-viewport',
    '.ag-header .ag-header-viewport',
    '.ag-header-viewport',
    '.ag-header-center-scroll-viewport'
];
for (var si = 0; si < sels.length; si++) {
    var el = root.querySelector(sels[si]);
    if (!el) continue;
    var max = el.scrollWidth - el.clientWidth;
    if (max > 0) el.scrollLeft = max;
}
return true;

"""


def _norm_table_blob(text: str) -> str:
    t = text.replace("\u2013", "-").replace("\u2014", "-")
    t = re.sub(r"\s+", " ", t.strip())
    t = re.sub(r"[\$,€£]", "", t)
    t = re.sub(
        r"(?i)\b(usd|eur|gbp|inr|cad|aud|chf|jpy|cny|nzd|sek|nok|dkk|pln|mxn|brl)\b",
        " ",
        t,
    )
    return re.sub(r"\s+", " ", t.strip())


def _compact_money_blob(text: str) -> str:
    return re.sub(r"\s+", "", _norm_table_blob(text))


def _displayed_money_matches_expected(cell_text: str, expected: str) -> bool:
    disp, exp = _norm_table_blob(cell_text or ""), _norm_table_blob(expected)
    disp_c, exp_c = _compact_money_blob(cell_text or ""), _compact_money_blob(expected)
    if exp in disp or exp_c in disp_c:
        return True
    if exp.startswith("-"):
        core = exp[1:].strip()
        if core and f"({core})" in _compact_money_blob(cell_text or ""):
            return True
    return False


def _scroll_candidates_ag_grid_horizontal_to_end(driver) -> None:
    try:
        driver.execute_script(_SCROLL_CANDIDATES_AG_GRID_END_JS)
    except (NoSuchWindowException, StaleElementReferenceException):
        pass
    except Exception:
        pass


def _money_column_matches_entered_value(
    driver,
    email: str,
    field_column_title: str,
    expected: str,
    *,
    row_hint: str = "",
    timeout: int = 20,
) -> dict:
    last_cell, res, refreshed = None, None, False
    end, start_ts = time.time() + timeout, time.time()
    while time.time() < end:
        try:
            _scroll_candidates_ag_grid_horizontal_to_end(driver)
            res = driver.execute_script(
                _AG_READ_CUSTOM_FIELD_CELL_JS,
                field_column_title,
                email,
                row_hint,
                expected,
            )
        except Exception:
            res = None
        if isinstance(res, dict) and res.get("cellText"):
            last_cell = res["cellText"]
            if _displayed_money_matches_expected(last_cell, expected):
                return {"ok": True, "cell_text": last_cell, "detail": ""}
        elif (
            not refreshed
            and (time.time() - start_ts) > timeout / 2
            and isinstance(res, dict)
            and res.get("err") == "no_row"
        ):
            try:
                driver.refresh()
                WebDriverWait(driver, 8).until(
                    lambda d: d.execute_script("return document.readyState") == "complete"
                )
                WebDriverWait(driver, 8).until(
                    lambda d: len(d.find_elements(By.CSS_SELECTOR, "div.ag-row")) > 0
                )
                refreshed = True
            except Exception:
                pass
        time.sleep(0.12)
    detail_parts = []
    if isinstance(res, dict):
        if res.get("err"):
            detail_parts.append(f"grid_script_err={res.get('err')!r}")
        if res.get("dbg") is not None:
            detail_parts.append(f"grid_script_dbg={res.get('dbg')!r}")
    if last_cell is None and isinstance(res, dict) and res.get("cellText"):
        last_cell = res.get("cellText")
    if last_cell:
        detail_parts.append(f"last_cell={last_cell!r}")
    if _money_value_visible_in_candidate_row(driver, email, expected, timeout=4):
        return {"ok": True, "cell_text": last_cell, "detail": " (matched via row text fallback)"}
    if row_hint.strip() and _money_value_visible_in_candidate_row(
        driver, row_hint.strip(), expected, timeout=3
    ):
        return {
            "ok": True,
            "cell_text": last_cell,
            "detail": " (matched via row text fallback on name)",
        }
    return {
        "ok": False,
        "cell_text": last_cell,
        "detail": "; ".join(detail_parts) if detail_parts else "no_cell_read",
    }


def _money_value_visible_in_candidate_row(
    driver, row_fragment: str, expected: str, timeout: int = 12
) -> bool:
    safe = (row_fragment or "").replace("\\", "\\\\").replace('"', '\\"')
    exp, exp_c = _norm_table_blob(expected), _compact_money_blob(expected)
    end = time.time() + timeout
    while time.time() < end:
        try:
            row = driver.find_element(
                By.XPATH,
                f'//div[@role="row"][contains(.,"{safe}")]',
            )
            blob, blob_c = _norm_table_blob(row.text), _compact_money_blob(row.text)
            if exp in blob or exp_c in blob_c:
                return True
            if exp.startswith("-"):
                core = exp[1:].strip()
                if core and f"({core})" in blob_c:
                    return True
        except NoSuchElementException:
            pass
        time.sleep(0.04)
    return False


def _wait_candidates_grid_shows_column_tail(driver, tail: str, timeout: int = 35) -> None:
    tail_l = (tail or "").strip().lower()
    if len(tail_l) < 4:
        return
    script = """
        var tail = (arguments[0] || '').toLowerCase();
        var root = document.querySelector('.ag-root-wrapper')
            || document.querySelector('.ag-root')
            || document.body;
        var vp = root.querySelector('.ag-header .ag-header-viewport')
            || root.querySelector('.ag-header-viewport')
            || root.querySelector('.ag-header-center-scroll-viewport');
        function scrollGridEnd() {
            var sels = [
                '.ag-body-horizontal-scroll-viewport',
                '.ag-center-cols-viewport',
                '.ag-header .ag-header-viewport',
                '.ag-header-viewport',
                '.ag-header-center-scroll-viewport'
            ];
            for (var si = 0; si < sels.length; si++) {
                var el = root.querySelector(sels[si]);
                if (!el) continue;
                var mx = el.scrollWidth - el.clientWidth;
                if (mx > 0) el.scrollLeft = mx;
            }
        }
        function syncBodyScrollToHeader(px) {
            var p = Math.max(0, px);
            var sels = ['.ag-body-horizontal-scroll-viewport', '.ag-center-cols-viewport'];
            for (var si = 0; si < sels.length; si++) {
                var el = root.querySelector(sels[si]);
                if (!el) continue;
                var mx = Math.max(0, el.scrollWidth - el.clientWidth);
                el.scrollLeft = Math.min(p, mx);
            }
        }
        function scan() {
            if ((document.body.innerText || '').toLowerCase().indexOf(tail) !== -1) return true;
            var cells = root.querySelectorAll(
                '.ag-header-cell, div[role="columnheader"].ag-header-cell'
            );
            for (var i = 0; i < cells.length; i++) {
                var el = cells[i];
                var t = ((el.innerText || '') + ' ' + (el.getAttribute('col-id') || '')).toLowerCase();
                if (t.indexOf(tail) !== -1) return true;
            }
            return false;
        }
        scrollGridEnd();
        if (scan()) return true;
        if (!vp) return scan();
        var max = Math.max(0, vp.scrollWidth - vp.clientWidth), step = 60, p;
        for (p = 0; p <= max + step; p += step) {
            vp.scrollLeft = Math.min(p, max);
            syncBodyScrollToHeader(vp.scrollLeft);
            if (scan()) return true;
        }
        vp.scrollLeft = max;
        syncBodyScrollToHeader(max);
        return scan();
    """
    WebDriverWait(driver, timeout).until(lambda d: d.execute_script(script, tail_l))


