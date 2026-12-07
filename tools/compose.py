#!/usr/bin/env python3
"""Церква «Спасіння» — збирач афіш.

Накладає на фон точний текст (шрифти пакета), бічні хвилі, рамку й оригінальний
логотип за правилами spasinnia-config.json.

    python compose.py spec.json
    # або: from compose import compose; compose({...})

Формат spec описано в spasinnia-config.json → compose.spec.
"""
import datetime
import json
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOTS = [HERE, os.path.dirname(HERE), os.getcwd(), '/mnt/data', '/mnt/user-data']
SKIP_DIRS = {'node_modules', 'venv', '.venv', '__pycache__', '.git'}
_index = None
_unzipped = False


def find(name):
    """Знаходить файл за назвою: у Custom GPT усі файли лежать пласко в /mnt/data."""
    global _index, _unzipped
    if not name:
        return None
    if os.path.isfile(name):
        return name
    if _index is None:
        _index = {}
        for root in ROOTS:
            if not os.path.isdir(root):
                continue
            base_depth = root.rstrip(os.sep).count(os.sep)
            for dp, dn, fn in os.walk(root):
                if dp.count(os.sep) - base_depth >= 4:
                    dn[:] = []
                dn[:] = [d for d in dn if not d.startswith('.') and d not in SKIP_DIRS]
                for f in fn:
                    _index.setdefault(f, os.path.join(dp, f))
    hit = _index.get(os.path.basename(name))
    zip_path = _index.get('spasinnia-all.zip') or _index.get('spasinnia-assets.zip')
    if hit is None and zip_path and not _unzipped:
        import zipfile
        _unzipped = True
        target = os.path.splitext(zip_path)[0]
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(target)
        _index = None
        return find(name)
    return hit


def hex_rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def deep_merge(base, over):
    out = dict(base)
    for k, v in over.items():
        out[k] = deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load_config(spec):
    cfg_path = find(spec.get('config') or 'spasinnia-config.json')
    if not cfg_path:
        raise FileNotFoundError('spasinnia-config.json не знайдено')
    with open(cfg_path, encoding='utf-8') as fh:
        return json.load(fh)


def resolve_format(value, config):
    key = ' '.join(value.lower().strip().split())
    return config['formats'].get('aliases', {}).get(key, key)


class Poster:
    def __init__(self, spec, config=None):
        self.cfg = config if config is not None else load_config(spec)
        self.spec = spec
        self.warnings = []
        self.fonts_used = {}
        preset = self.cfg['presets'][spec['preset']]
        self.scene = None
        variant = spec.get('variant')
        if variant:
            v = dict(preset.get('variants', {}).get(variant) or {})
            if not v:
                self.warnings.append(f'варіант {variant} не знайдено')
            self.scene = v.pop('scene', None)
            v.pop('when', None)
            preset = deep_merge(preset, v)
        theme = spec.get('theme')
        if theme and theme != 'default':
            t = self.cfg['brand'].get('event_themes', {}).get(theme)
            if not isinstance(t, dict):
                self.warnings.append(f'тему {theme} не знайдено — палітра пресету')
            elif preset.get('theme_palette'):
                preset = deep_merge(preset, {k: t[k] for k in ('colors', 'logo') if k in t})
        self.p = preset
        fmt = resolve_format(spec.get('format') or preset['default_format'], self.cfg)
        if fmt == 'all':
            raise ValueError('Для format=all використовуй compose(spec) або build_prompts(spec)')
        f = self.cfg['formats'][fmt]
        self.fmt = fmt
        self.W, self.H = f['px']
        self.S = min(self.W, self.H)
        self.orient = f['orientation']
        self.texts = {k: v for k, v in (spec.get('texts') or {}).items() if v}
        self.season = spec.get('season') or self._season_now()
        self.size_scale = 1.0
        self._fundraiser_layout = None
        self._qr_path = None
        self.metrics = {}
        if self.p['layout'] == 'fundraiser_panel':
            if not self.texts.get('fundraising_goal'):
                self.texts.pop('goal_label', None)
            else:
                self.texts.setdefault('goal_label', 'Ціль збору')
            show = spec.get('show_qr')
            if show is not None and not isinstance(show, bool):
                raise ValueError('show_qr має бути true, false або null')
            if show is None:
                show = self.fmt in self.p['qr']['default_formats'] and bool(spec.get('qr_code'))
            if show:
                self._qr_path = find(spec.get('qr_code'))
                if not self._qr_path:
                    self.warnings.append('QR запитано, але файл не знайдено')
                else:
                    # Require a complete square QR raster, including its quiet zone.
                    try:
                        with Image.open(self._qr_path) as qr:
                            if qr.format != 'PNG' or qr.width != qr.height or qr.width < 29:
                                raise ValueError('потрібен квадратний PNG з білими полями')
                            rgb = qr.convert('RGBA')
                            white = Image.new('RGBA', rgb.size, 'white')
                            white.alpha_composite(rgb)
                            gray = white.convert('L')
                            if gray.getextrema()[0] > 80 or any(
                                edge.getextrema()[0] < 240 for edge in (
                                    gray.crop((0, 0, gray.width, 1)),
                                    gray.crop((0, gray.height - 1, gray.width, gray.height)),
                                    gray.crop((0, 0, 1, gray.height)),
                                    gray.crop((gray.width - 1, 0, gray.width, gray.height)))):
                                raise ValueError('QR повинен мати темний код та білі поля')
                    except (OSError, ValueError) as exc:
                        self.warnings.append(f'QR не додано: {exc}')
                        self._qr_path = None

    def background_prompt(self):
        brand = self.cfg['brand']
        background = self.p['background']
        layout = self.cfg['layouts'][self.p['layout']]
        templates = self.cfg['prompt_templates']
        style_defaults = templates.get('visual_style_defaults', {})
        style_id = self.spec.get('visual_style') or style_defaults.get(self.spec['preset'], style_defaults.get('default'))
        style = templates['visual_styles'][style_id] if style_id else background['style']
        scene = (self.spec.get('prompt_scene') or '').strip()
        theme_id = self.spec.get('theme')
        theme = brand.get('event_themes', {}).get(theme_id, {})
        if not isinstance(theme, dict) or theme_id == 'default' or self.p['category'] not in ('event', 'volunteer'):
            theme = {}
        seasonal = background.get('motifs_by_season', {})
        motifs = theme.get('motifs') or background.get('motifs') or seasonal.get(self.season)
        if not motifs:
            motifs = seasonal['winter']
        axes = brand['variation']['axes']
        choices = (
            [scene or self.scene] if scene or self.scene else motifs,
            (not scene and background.get('positions')) or layout['motif_positions'],
            (not scene and background.get('lights')) or axes['light'],
            axes['scale'],
        )
        code = self.spec.get('variation_code')
        if code:
            try:
                indices = tuple(int(part) for part in code.split('-'))
                if len(indices) != len(choices) or any(
                    not 1 <= index <= len(values) for index, values in zip(indices, choices)
                ):
                    raise ValueError
            except ValueError:
                raise ValueError(f'Код варіанту має містити 4 числа в межах {[len(v) for v in choices]}') from None
        else:
            indices = tuple(random.randint(1, len(values)) for values in choices)
        motif, position, light, scale = (values[index - 1] for values, index in zip(choices, indices))
        motif = motif.replace('{THEME}', self.spec.get('prompt_theme') or 'the event theme')
        surface = theme.get('surface') if self.p.get('theme_palette') else None
        if scene:
            surface = 'natural materials and atmosphere appropriate to the scene'
        seasonal_accent = self.spec.get('seasonal_accent')
        accent = ''
        if seasonal_accent and theme_id not in ('advent', 'passion_easter') and self.p['category'] in ('event', 'volunteer'):
            accent = ', accented near the main subject with ' + brand['seasonal_accents'][seasonal_accent]['accent']

        composition = '' if scene else background.get('composition') or layout['empty_words']
        geometry = self.layout_geometry()
        if self.p['layout'] == 'fundraiser_panel':
            composition += ' Keep the main subject fully visible in the photograph area after cropping; no text, graphics, or QR codes.'
        if self.p['layout'] == 'youtube_block':
            side = self.spec.get('side', 'left')
            geometry = {'body': geometry[f'block_{side}']}
            composition = f'Keep the main subject on the {"right" if side == "left" else "left"}.'
            position = f'the {"right" if side == "left" else "left"} third'
            if self.orient == 'portrait':
                position = f'the upper {"right" if side == "left" else "left"} above the lettering area'
                composition = 'Place the motif above the lettering block and keep the block visually even.'
        for slot in ('header', 'body', 'footer', 'title', 'schedule'):
            if slot in geometry and (slot not in ('header', 'footer') or self.p.get(slot)):
                x, y, w, h = self.text_zone(geometry[slot], slot)
                composition += (
                    f' Keep the {slot} lettering area at {x:.0%}–{x+w:.0%} width '
                    f'and {y:.0%}–{y+h:.0%} height visually quiet.'
                )
        ink = self.p.get('colors', {}).get('ink')
        if ink and ink != 'auto':
            rgb = self.color('ink')
            tone = 'dark' if sum(rgb) / 3 > 160 else 'light'
            composition += f' Keep the main lettering zone uniformly {tone} for contrast.'
        if self.fmt == '9:16':
            composition += ' Keep essential details away from the upper 12% and lower 17%.'
        elif self.fmt == 'youtube':
            composition += ' Keep the lower-right corner clear for the playback timestamp.'
        logo = self.p.get('logo', {})
        reserved_corner = ''
        if self.p['layout'] != 'youtube_block':
            x, y, w, h = self.logo_zone()
            corner_tone = 'dark' if logo.get('tone') == 'light' else 'light'
            reserved_corner = (
                f'Leave a plain {corner_tone} patch in the upper left, at {x:.0%}–{x+w:.0%} '
                f'width and {y:.0%}–{y+h:.0%} height.'
            )
            if logo.get('position') == 'center_below_text':
                reserved_corner += ' Also leave a small uncluttered patch just below the centred headline.'
        colors = self.p.get('colors', {})
        palette = ', '.join(
            f'{role} #{bytes(self.color(role)).hex().upper()}'
            for role in ('bg', 'accent', 'muted') if colors.get(role) and colors[role] != 'auto'
        )
        format_name = {'4:5': 'portrait poster', '9:16': 'story poster', '1:1': 'square poster',
                       '16:9': 'landscape poster', 'youtube': 'video thumbnail'}[self.fmt]
        if scene:
            palette = 'natural colours appropriate to the scene, with subdued tones around lettering areas'
        template = templates['background']
        prompt = template.format(
            FORMAT_USE=format_name, RATIO='16:9' if self.fmt == 'youtube' else self.fmt,
            PX=f'{self.W} × {self.H}', SURFACE=surface or background['surface'],
            MOTIF=motif, SEASONAL_ACCENT=accent, POSITION=position, SCALE=scale, LIGHT=light,
            EMPTY_WORDS=composition, LOGO_WORDS=reserved_corner, PALETTE_HEX=palette or 'as described in the scene',
            WAVES_PHRASE='', STYLE=style, NEGATIVE=brand['negative'],
        )
        return '-'.join(map(str, indices)), ' '.join(prompt.split())

    # ---------- кольори, шрифти, стилі ----------
    @staticmethod
    def _season_now():
        m = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=2))).month
        return {12: 'winter', 1: 'winter', 2: 'winter', 3: 'spring', 4: 'spring', 5: 'spring',
                6: 'summer', 7: 'summer', 8: 'summer'}.get(m, 'autumn')

    def color(self, name):
        if not name:
            return None
        if name.startswith('#'):
            return hex_rgb(name)
        roles = self.p.get('colors', {})
        if name in roles:
            name = roles[name]
        if name == 'season':
            name = self.p.get('season_accent', {}).get(self.season, 'terracotta')
        if name == 'auto':
            name = 'white' if self.spec.get('logo_tone') == 'light' else 'black'
        return hex_rgb(self.cfg['brand']['palette'][name]['hex'])

    def font(self, role, px):
        px = max(6, int(round(px)))
        spec = self.cfg['brand']['fonts'][role]
        for i, fname in enumerate(spec['files']):
            path = find(fname)
            if path:
                if i > 0 and role not in self.fonts_used:
                    self.warnings.append(f'{role}: немає {spec["files"][0]}, взято {fname}')
                self.fonts_used[role] = fname
                return ImageFont.truetype(path, px)
        for fallback in ('DejaVuSans-Bold.ttf', 'DejaVuSans.ttf'):
            path = find(fallback) or (f'/usr/share/fonts/truetype/dejavu/{fallback}'
                                      if os.path.exists(f'/usr/share/fonts/truetype/dejavu/{fallback}') else None)
            if path:
                self.warnings.append(f'{role}: шрифтів пакета немає, взято {fallback}')
                self.fonts_used[role] = fallback
                return ImageFont.truetype(path, px)
        self.warnings.append(f'{role}: жодного шрифту не знайдено')
        return ImageFont.load_default(px)

    def style(self, slot):
        st = dict(self.cfg['brand']['type_defaults'].get(slot, {}))
        st.update(self.p.get('type', {}).get(slot, {}))
        return st

    def zone(self, rect):
        x, y, w, h = rect
        return [x * self.W, y * self.H, w * self.W, h * self.H]

    def layout_geometry(self):
        layout = self.cfg['layouts'][self.p['layout']]
        geometry = layout.get(self.fmt, layout[self.orient])
        if self.p['layout'] != 'fundraiser_panel':
            return geometry
        if self._fundraiser_layout is not None:
            return self._fundraiser_layout
        L = dict(geometry)
        rules = layout['adaptive']
        x, y, w, h = L['body']
        # Measure the actual slots, not just the number of characters. Discard
        # trial diagnostics: only final typography should report font warnings.
        old_warnings, old_fonts = self.warnings[:], dict(self.fonts_used)
        items = self.slots(self.p['body'], w * self.W)
        self.warnings[:] = old_warnings
        self.fonts_used = old_fonts
        total = sum(it['height'] for it in items) + sum(it['gap'] for it in items[1:])
        qr_side = rules['qr_side_fraction'] * self.S if self._qr_path else 0
        qr_gap = rules['qr_gap_fraction'] * self.S if qr_side else 0
        if self.orient == 'landscape':
            end = y + h
            if qr_side:
                L['qr'] = [x, end - qr_side / self.H, qr_side / self.W, qr_side / self.H]
                end -= (qr_side + qr_gap) / self.H
            L['body'] = [x, y, w, end - y]
        else:
            pad = rules['panel_padding']
            end = 0.81 if self.fmt == '9:16' else 0.96
            if qr_side:
                L['qr'] = [x, end - qr_side / self.H, qr_side / self.W, qr_side / self.H]
                end -= (qr_side + qr_gap) / self.H
            ideal = end - pad - total / (self.H * rules['target_utilization'])
            # Preserve enough room for the subject and for the text. Stories
            # have a smaller safe area, so their maximum is lower.
            upper = min(rules['photo_max'], end - pad - 0.12)
            lower = min(rules['photo_min'], upper)
            split = max(lower, min(upper, ideal))
            L['photo'] = [0, 0, 1, split]
            L['panel'] = [0, split, 1, 1 - split]
            L['body'] = [x, split + pad, w, end - split - pad]
        self._fundraiser_layout = L
        return L

    def logo_zone(self):
        logo = self.p.get('logo', {})
        rect = logo.get('zone') or self.cfg['brand']['logo']['positions']['top_left']['zone']
        if self.fmt != '9:16':
            return rect
        x, y, w, h = rect
        return [x, max(y, 0.12), w, min(h, 0.10)]

    def text_zone(self, rect, slot):
        if self.fmt != '9:16':
            return rect
        x, y, w, h = rect
        y = max(y, 0.12)
        if slot == 'footer':
            y = min(y, 0.83 - h)
        return [x, y, w, min(h, 0.83 - y)]

    # ---------- текст ----------
    @staticmethod
    def _width(txt, fnt, tr):
        return fnt.getlength(txt) + tr * max(0, len(txt) - 1)

    def _wrap(self, text, fnt, maxw, tr):
        lines = []
        for para in text.split('\n'):
            cur = ''
            for word in para.split():
                trial = f'{cur} {word}'.strip()
                if not cur or self._width(trial, fnt, tr) <= maxw:
                    cur = trial
                else:
                    lines.append(cur)
                    cur = word
            lines.append(cur)
        return lines

    def measure_slot(self, slot, text, maxw):
        st = self.style(slot)
        if st.get('case') == 'upper':
            text = text.upper()
        start = st.get('size', 0.03) * self.S * self.size_scale
        size, max_lines = start, st.get('max_lines', 3)
        pill = st.get('pill')
        avail = maxw - (1.2 * size if pill else 0)
        while True:
            fnt = self.font(st.get('font', 'sans_medium'), size)
            tr = st.get('tracking', 0) * size
            lines = self._wrap(text, fnt, avail, tr)
            widest = max(self._width(ln, fnt, tr) for ln in lines)
            if (len(lines) <= max_lines and widest <= avail) or size < start * 0.55:
                break
            size *= 0.94
            avail = maxw - (1.2 * size if pill else 0)
        if size < start * 0.55:
            self.warnings.append(f'{slot}: текст задовгий, не вміщається навіть зменшеним')
        elif size < start * 0.98:
            self.warnings.append(f'{slot}: шрифт зменшено до {int(100 * size / start)}%, щоб уміститися')
        lh = size * st.get('line_height', 1.2)
        height = lh * len(lines) + (0.7 * size if pill else 0)
        return {'slot': slot, 'st': st, 'lines': lines, 'font': fnt, 'size': size, 'tr': tr,
                'lh': lh, 'height': height, 'width': widest + (1.2 * size if pill else 0),
                'gap': st.get('gap_before', 0.02) * self.S * (self.size_scale if self.p['layout'] == 'fundraiser_panel' else 1)}

    def draw_line(self, img, x, baseline, text, it, line_idx=0):
        st, fnt, size, tr = it['st'], it['font'], it['size'], it['tr']
        styles = st.get('line_styles') or ['fill']
        mode = styles[min(line_idx, len(styles) - 1)]
        rgb = self.color(st.get('color', 'ink'))
        alpha = int(255 * st.get('opacity', 1))
        layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)

        def put(dr, fill, stroke=0, stroke_fill=None, dx=0, dy=0):
            cx = x + dx
            chars = [text] if not tr else list(text)
            for ch in chars:
                dr.text((cx, baseline + dy), ch, font=fnt, anchor='ls', fill=fill,
                        stroke_width=stroke, stroke_fill=stroke_fill)
                cx += fnt.getlength(ch) + tr

        if st.get('shadow'):
            sh = Image.new('RGBA', img.size, (0, 0, 0, 0))
            put(ImageDraw.Draw(sh), (0, 0, 0, 110), dy=size * 0.04)
            img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(size * 0.06)))
        if st.get('glow'):
            gl = Image.new('RGBA', img.size, (0, 0, 0, 0))
            put(ImageDraw.Draw(gl), self.color(st['glow']) + (255,))
            gl = gl.filter(ImageFilter.GaussianBlur(size * 0.16))
            img.alpha_composite(gl)
            img.alpha_composite(gl)
        if mode == 'outline':
            put(d, (0, 0, 0, 0), stroke=max(1, round(size * 0.022)), stroke_fill=rgb + (alpha,))
        else:
            put(d, rgb + (alpha,))
        img.alpha_composite(layer)

    def draw_stack(self, img, items, rect, anchor='top', align='left'):
        """Малює список виміряних слотів у зоні. Повертає bbox блоку."""
        if not items:
            return None
        x0, y0, w, h = rect
        total = sum(it['height'] for it in items) + sum(it['gap'] for it in items[1:])
        if total > h * 1.02:
            self.warnings.append(f'блок тексту ({int(total)} px) вищий за зону ({int(h)} px)')
        y = {'top': y0, 'middle': y0 + (h - total) / 2, 'bottom': y0 + h - total}[anchor]
        top, minx, maxx = y, x0 + w, x0
        d = ImageDraw.Draw(img)
        for i, it in enumerate(items):
            if i:
                y += it['gap']
            pill = it['st'].get('pill')
            if pill:
                pad = 0.6 * it['size']
                bw, bh = it['width'], it['height']
                bx = {'left': x0, 'center': x0 + (w - bw) / 2, 'right': x0 + w - bw}[align]
                d.rounded_rectangle([bx, y, bx + bw, y + bh], radius=bh / 2, fill=self.color(pill['bg']))
                it = dict(it, st=dict(it['st'], color=pill['fg']))
                ly = y + 0.35 * it['size']
                for j, ln in enumerate(it['lines']):
                    self.draw_line(img, bx + pad, ly + it['lh'] / 2 + 0.36 * it['size'], ln, it, j)
                    ly += it['lh']
                minx, maxx = min(minx, bx), max(maxx, bx + bw)
                it['_bottom'] = y + bh
            else:
                for j, ln in enumerate(it['lines']):
                    lw = self._width(ln, it['font'], it['tr'])
                    lx = {'left': x0, 'center': x0 + (w - lw) / 2, 'right': x0 + w - lw}[align]
                    self.draw_line(img, lx, y + j * it['lh'] + it['lh'] / 2 + 0.36 * it['size'], ln, it, j)
                    minx, maxx = min(minx, lx), max(maxx, lx + lw)
                it['_bottom'] = y + it['height']
            it['_top'] = y
            y += it['height']
        return [minx, top, maxx, y]

    # ---------- графічні елементи ----------
    def draw_waves(self, img):
        g = self.cfg['brand']['waves']['geometry']
        rgb = self.color(self.p['colors'].get('waves', 'ochre'))
        k = 4
        strip_w = int(0.075 * self.W)
        layer = Image.new('RGBA', (strip_w * k, self.H * k), (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        pts = g['points']

        def bez(p0, p1, p2, p3, n=160):
            out = []
            for i in range(n + 1):
                t = i / n
                a, b, c, e = (1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t ** 2, t ** 3
                out.append((a * p0[0] + b * p1[0] + c * p2[0] + e * p3[0],
                            a * p0[1] + b * p1[1] + c * p2[1] + e * p3[1]))
            return out

        curve = bez(*pts[0:4]) + bez(*pts[3:7])[1:]
        for i, (sw, op) in enumerate(zip(g['stroke_px_at_1080'], g['opacity'])):
            off = i * g['line_offset']
            line = [((x + off) * self.W * k, y * self.H * k) for x, y in curve]
            d.line(line, fill=rgb + (int(255 * op),), width=max(1, round(sw * self.S / 1080 * k)), joint='curve')
        layer = layer.resize((strip_w, self.H), Image.LANCZOS)
        img.alpha_composite(layer, (0, 0))
        img.alpha_composite(layer.transpose(Image.FLIP_LEFT_RIGHT), (self.W - strip_w, 0))

    def draw_frame(self, img):
        inset = 0.025 * self.S
        rgb = self.color(self.p['colors'].get('frame', 'paper'))
        layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).rectangle([inset, inset, self.W - inset, self.H - inset],
                                        outline=rgb + (int(255 * 0.45),), width=max(1, round(self.S / 1080)))
        img.alpha_composite(layer)

    def draw_stroke(self, img, x, y, align_w=None):
        s = self.p['stroke']
        length, th = s['length'] * self.S, max(2, s['thickness'] * self.S)
        if align_w is not None:
            x = x + (align_w - length) / 2
        ImageDraw.Draw(img).rectangle([x, y, x + length, y + th], fill=self.color(s['color']))
        return th

    def draw_divider(self, img, cx, y, width, kind):
        rgb = self.color('accent') + (230,)
        d = ImageDraw.Draw(img)
        lw = max(1, round(self.S / 900))
        if kind == 'diamond':
            r = 0.012 * self.S
            d.line([cx - width / 2, y, cx - r * 1.6, y], fill=rgb, width=lw)
            d.line([cx + r * 1.6, y, cx + width / 2, y], fill=rgb, width=lw)
            d.polygon([(cx - r, y), (cx, y - r * 0.7), (cx + r, y), (cx, y + r * 0.7)], outline=rgb, width=lw)
        else:
            d.line([cx - width / 2, y, cx + width / 2, y], fill=rgb, width=lw)

    def scrim(self, img, zone, rgb, opacity):
        grad = Image.new('L', img.size, 0)
        gd = ImageDraw.Draw(grad)
        if zone == 'top':
            span = int(0.38 * self.H)
            for yy in range(span):
                gd.line([(0, yy), (self.W, yy)], fill=int(255 * opacity * (1 - yy / span) ** 1.6))
        elif zone == 'left':
            span = int(0.6 * self.W)
            for xx in range(span):
                gd.line([(xx, 0), (xx, self.H)], fill=int(255 * opacity * (1 - xx / span) ** 1.4))
        elif zone == 'bottom':
            span = int(0.45 * self.H)
            for yy in range(span):
                gd.line([(0, self.H - yy), (self.W, self.H - yy)], fill=int(255 * opacity * (1 - yy / span) ** 1.4))
        layer = Image.new('RGBA', img.size, rgb + (255,))
        layer.putalpha(grad)
        img.alpha_composite(layer)

    def logo_image(self, variant, tone):
        light = {'horizontal': 'white'}.get(variant, 'cream')
        name = f"logo-{variant}-{light if tone == 'light' else 'black'}.png"
        path = find(name)
        if not path:
            self.warnings.append(f'логотип {name} не знайдено — зона лишилась порожньою')
            return None
        return Image.open(path).convert('RGBA')

    def auto_tone(self, img, rect):
        x, y, w, h = [int(v) for v in rect]
        region = img.crop((x, y, x + max(1, w), y + max(1, h))).convert('L').resize((32, 32))
        mean = sum(region.tobytes()) / 1024
        return 'dark' if mean > 140 else 'light'

    def place_logo(self, img, rect, variant, tone, align='left'):
        logo = self.logo_image(variant, tone)
        if logo is None:
            return
        x, y, w, h = rect
        pad_w, pad_h = 0.08 * w, 0.08 * h
        scale = min((w - 2 * pad_w) / logo.width, (h - 2 * pad_h) / logo.height)
        logo = logo.resize((max(1, int(logo.width * scale)), max(1, int(logo.height * scale))), Image.LANCZOS)
        lx = x + pad_w if align == 'left' else x + (w - logo.width) / 2
        img.alpha_composite(logo, (int(lx), int(y + pad_h)))

    # ---------- фон ----------
    def fit(self, path, w, h, focus=(0.5, 0.5)):
        im = Image.open(path).convert('RGB')
        scale = max(w / im.width, h / im.height)
        im = im.resize((max(w, round(im.width * scale)), max(h, round(im.height * scale))), Image.LANCZOS)
        left = int((im.width - w) * focus[0])
        top = int((im.height - h) * focus[1])
        return im.crop((left, top, left + w, top + h))

    def base(self):
        bg = self.spec.get('background')
        bg_path = find(bg) if bg else None
        if bg and not bg_path:
            self.warnings.append(f'фон {bg} не знайдено — суцільний колір')
        if self.p['layout'] in ('photo_panel', 'fundraiser_panel'):
            return self.base_panel(find(self.spec.get('photo')) or bg_path)
        if bg_path:
            return self.fit(bg_path, self.W, self.H, self.spec.get('focus', (0.5, 0.5))).convert('RGBA')
        rgb = self.color(self.p.get('colors', {}).get('bg', 'paper')) if self.p.get('colors', {}).get('bg') else (40, 40, 40)
        img = Image.new('RGBA', (self.W, self.H), rgb + (255,))
        noise = Image.effect_noise((self.W, self.H), 18).convert('RGBA')
        noise.putalpha(14)
        img.alpha_composite(noise)
        return img

    def base_panel(self, photo_path):
        L = self.layout_geometry()
        rgb = self.color('bg')
        img = Image.new('RGBA', (self.W, self.H), rgb + (255,))
        px, py, pw, ph = [int(v) for v in self.zone(L['photo'])]
        if photo_path:
            photo = self.fit(photo_path, pw, ph, self.spec.get('focus', (0.5, 0.4))).convert('RGBA')
            img.alpha_composite(photo, (px, py))
            fade = int(0.07 * self.S)
            mask = Image.new('L', (self.W, self.H), 0)
            md = ImageDraw.Draw(mask)
            panel = self.zone(L['panel'])
            for i in range(fade):
                a = int(255 * (1 - i / fade) ** 1.5)
                if self.orient == 'landscape':
                    xx = panel[0] + panel[2] + i
                    md.line([(xx, 0), (xx, self.H)], fill=a)
                else:
                    yy = panel[1] - i
                    md.line([(0, yy), (self.W, yy)], fill=a)
            layer = Image.new('RGBA', img.size, rgb + (255,))
            layer.putalpha(mask)
            img.alpha_composite(layer)
        else:
            self.warnings.append('немає фото для photo_panel — зона фото лишилась кольором фону')
        return img

    # ---------- макети ----------
    def waves_on(self):
        if self.spec.get('waves') is not None:
            return bool(self.spec['waves'])
        cat = self.p.get('category')
        if cat in ('weekly', 'youtube'):
            return False
        if cat == 'festive':
            return bool(self.texts.get('place')) or ':' in self.texts.get('when', '')
        return True

    def slots(self, names, maxw):
        return [self.measure_slot(n, self.texts[n], maxw) for n in names if self.texts.get(n)]

    def render_standard(self, img):
        L = self.layout_geometry()
        align, anchor = L.get('align', 'left'), L.get('anchor', 'top')
        body_rect = self.zone(self.text_zone(L['body'], 'body'))
        if self.p.get('scrim'):
            sc = self.p['scrim']
            self.scrim(img, sc['zone'], self.color(sc['color']), sc['opacity'])
        if self.waves_on():
            self.draw_waves(img)
            if self.p.get('frame', True) is not False:
                self.draw_frame(img)

        items = self.slots(self.p.get('body', []), body_rect[2])
        total = sum(it['height'] for it in items) + sum(it['gap'] for it in items[1:])
        if total > body_rect[3]:
            self.size_scale = max(0.7, body_rect[3] / total)
            items = self.slots(self.p.get('body', []), body_rect[2])
            self.warnings.append(f'увесь блок тексту зменшено до {int(100 * self.size_scale)}%, щоб уміститися')
            self.size_scale = 1.0
        divider = self.p.get('divider')
        if divider:
            for idx, it in enumerate(items):
                if it['slot'] == 'title' and idx + 1 < len(items):
                    items[idx + 1]['gap'] += 0.05 * self.S
        bbox = self.draw_stack(img, items, body_rect, anchor, align)
        if self.p['layout'] == 'fundraiser_panel':
            self.check_fundraiser_geometry(items, body_rect, bbox, L)
            if self._qr_path and L.get('qr'):
                self.draw_fundraiser_qr(img, L['qr'])
        if divider and bbox:
            for idx, it in enumerate(items):
                if it['slot'] == 'title' and idx + 1 < len(items):
                    gy = (it['_bottom'] + items[idx + 1]['_top']) / 2
                    width = min(body_rect[2], 0.5 * self.S)
                    cx = body_rect[0] + width / 2 if align == 'left' else body_rect[0] + body_rect[2] / 2
                    self.draw_divider(img, cx, gy, width, divider)
        stroke = self.p.get('stroke')
        if stroke and bbox and items:
            if stroke['where'] == 'above_kicker':
                th = stroke['thickness'] * self.S
                y = items[0]['_top'] - 0.03 * self.S - th
                self.draw_stroke(img, body_rect[0], y, None if align == 'left' else body_rect[2])

        for key, anc in (('header', 'top'), ('footer', 'bottom')):
            if self.p.get(key) and L.get(key):
                rect = self.zone(self.text_zone(L[key], key))
                its = self.slots(self.p[key], rect[2])
                if its:
                    self.draw_stack(img, its, rect, anc, align)

        lg = self.p.get('logo', {})
        pos = lg.get('position', 'top_left')
        body_lines = sum(len(it['lines']) for it in items)
        if pos == 'center_below_text':
            if align == 'center' and bbox and body_lines <= 2:
                w = 0.09 * self.S
                rect = [self.W / 2 - w / 2, bbox[3] + 0.04 * self.S, w, w * 1.8]
                if self.fmt != '9:16' or rect[1] + rect[3] <= 0.83 * self.H:
                    self.place_logo(img, rect, 'mark', lg.get('tone', 'dark'), 'center')
                    return
            pos = lg.get('fallback_position', 'top_left')
            variant = 'vertical'
        else:
            variant = lg.get('variant', 'vertical')
        self.place_logo(img, self.zone(self.logo_zone()), variant, lg.get('tone', 'dark'))

    def check_fundraiser_geometry(self, items, rect, bbox, geometry):
        rules = self.cfg['layouts']['fundraiser_panel']['adaptive']
        self.metrics['photo_fraction'] = round(geometry['photo'][2] * geometry['photo'][3], 3)
        self.metrics['qr_included'] = False
        if not bbox:
            self.warnings.append('порожній текстовий блок збору')
            return
        utilization = (bbox[3] - bbox[1]) / rect[3]
        self.metrics['body_utilization'] = round(utilization, 3)
        self.metrics['body_bbox'] = [round(v) for v in bbox]
        if utilization < rules['min_utilization']:
            self.warnings.append('збір: забагато вільного простору в текстовій панелі — переглянь композицію')
        if (bbox[0] < rect[0] - 1 or bbox[1] < rect[1] - 1 or
                bbox[2] > rect[0] + rect[2] + 1 or bbox[3] > rect[1] + rect[3] + 1):
            self.warnings.append('збір: текст виходить за межі панелі')
        slots = {it['slot']: it for it in items}
        goal = slots.get('fundraising_goal')
        if goal:
            detail = max((slots[k]['size'] for k in ('recipient', 'description') if k in slots), default=0)
            if detail and goal['size'] < 1.5 * detail:
                self.warnings.append('збір: сума недостатньо виділена відносно уточнень')
            self.metrics['goal_font_px'] = round(goal['size'])
        # A 12 px glyph on the 320 px preview is a conservative review trigger,
        # not a substitute for checking the exported image visually.
        for it in items:
            if it['slot'] in ('title', 'fundraising_goal') and it['size'] * 320 / self.W < 12:
                self.warnings.append(f"збір: {it['slot']} замалий у прев’ю 320 px")

    def draw_fundraiser_qr(self, img, rect):
        x, y, w, h = (round(v) for v in self.zone(rect))
        side = min(w, h)
        with Image.open(self._qr_path) as qr:
            raster = Image.new('RGBA', qr.size, 'white')
            raster.alpha_composite(qr.convert('RGBA'))
            # Nearest neighbour avoids introducing grey edges. The supplied
            # raster must already contain the full quiet zone. Never redraw it.
            raster = raster.resize((side, side), Image.Resampling.NEAREST)
            img.alpha_composite(raster, (x, y))
        self.metrics['qr_included'] = True
        self.metrics['qr_bbox'] = [x, y, x + side, y + side]
        self.metrics['qr_scan_verified'] = False  # human scan required

    def render_weekly(self, img):
        L = self.layout_geometry()
        trect = self.zone(self.text_zone(L['title'], 'title'))
        title = self.texts.get('title') or self.p.get('title_text', 'Події\nтижня')
        t_it = self.measure_slot('title', title, trect[2])
        if t_it['height'] > trect[3]:
            self.size_scale = trect[3] / t_it['height'] * 0.98
            t_it = self.measure_slot('title', title, trect[2])
            self.size_scale = 1.0
        bbox = self.draw_stack(img, [t_it], trect, 'top', 'left')
        if self.p.get('stroke') and bbox:
            self.draw_stroke(img, trect[0], bbox[3] + 0.045 * self.S)
        srect = self.zone(self.text_zone(L['schedule'], 'schedule'))
        days = self.spec.get('schedule') or self.p.get('sample_schedule', [])
        scale = 1.0
        while True:
            blocks, total = [], 0
            for di, day in enumerate(days):
                lab = self.measure_slot('day', day['day'], srect[2])
                its = [self.measure_slot('item', t, srect[2]) for t in day.get('items', [])]
                h = lab['height'] + 0.012 * self.S + sum(i['height'] for i in its)
                blocks.append((lab, its, h))
                total += h + (0.07 * self.S if di else 0)
            if total <= srect[3] or scale < 0.6:
                break
            scale *= 0.92
            self.p = deep_merge(self.p, {'type': {
                'day': {'size': self.style('day')['size'] * 0.92},
                'item': {'size': self.style('item')['size'] * 0.92}}})
        if total > srect[3]:
            self.warnings.append('розклад не вміщається — скороти пункти')
        y = srect[1] + (srect[3] - total) / 2
        for di, (lab, its, h) in enumerate(blocks):
            if di:
                gap = 0.07 * self.S
                ly = y + gap / 2
                lw = max(1, round(self.S / 900))
                ImageDraw.Draw(img).line([srect[0], ly, srect[0] + srect[2], ly],
                                         fill=self.color('accent') + (150,), width=lw)
                y += gap
            self.draw_stack(img, [lab], [srect[0], y, srect[2], lab['height']], 'top', 'left')
            y += lab['height'] + 0.012 * self.S
            for it in its:
                self.draw_stack(img, [it], [srect[0], y, srect[2], it['height']], 'top', 'left')
                y += it['height']
        lg = self.p['logo']
        self.place_logo(img, self.zone(self.logo_zone()),
                        lg.get('variant', 'mark'), lg.get('tone', 'dark'))

    def render_youtube(self, img):
        L = self.layout_geometry()
        side = self.spec.get('side', 'left')
        rect = self.zone(self.text_zone(L[f'block_{side}'], 'body'))
        tone = self.spec.get('logo_tone') or self.auto_tone(img, rect)
        self.spec['logo_tone'] = 'light' if tone == 'light' else 'dark'
        defaults = self.p.get('defaults', {})
        title = self.texts.get('title') or defaults.get('title', '')
        date, time = self.texts.get('date', ''), self.texts.get('time') or defaults.get('time', '')
        logo = self.logo_image('horizontal', 'light' if tone == 'light' else 'dark')
        lh = 0.19 * self.S
        if logo:
            lh = min(lh, rect[2] * logo.height / logo.width)
        lw = logo.width * lh / logo.height if logo else 0
        t_it = self.measure_slot('title', title, rect[2])
        d_it = self.measure_slot('datetime', date, rect[2]) if date else None
        tm_it = self.measure_slot('datetime', time, rect[2]) if time else None
        row_w = (d_it['width'] if d_it else 0) + (tm_it['width'] if tm_it else 0) + 0.06 * self.S
        group_w = max(lw, t_it['width'], row_w)
        x = rect[0] if side == 'left' else rect[0] + rect[2] - group_w
        y = rect[1]
        if logo:
            logo = logo.resize((int(lw), int(lh)), Image.LANCZOS)
            img.alpha_composite(logo, (int(x - 0.012 * lh), int(y)))
        y += lh + 0.03 * self.S
        self.draw_stack(img, [t_it], [x, y, group_w, t_it['height']], 'top', 'left')
        y += t_it['height'] + 0.008 * self.S
        if d_it:
            self.draw_stack(img, [d_it], [x, y, group_w, d_it['height']], 'top', 'left')
        if tm_it:
            self.draw_stack(img, [tm_it], [x, y, group_w, tm_it['height']], 'top', 'right')
        if self.fmt == 'youtube' and y + (d_it or t_it)['height'] > 0.82 * self.H and side == 'right':
            self.warnings.append('група тексту заходить у зону таймкоду YouTube')

    def render(self):
        img = self.base()
        layout = self.p['layout']
        if layout == 'weekly_schedule':
            self.render_weekly(img)
        elif layout == 'youtube_block':
            self.render_youtube(img)
        else:
            self.render_standard(img)
        return img.convert('RGB')


def render_output(poster):
    spec = poster.spec
    img = poster.render()
    out = spec.get('out') or os.path.join('/mnt/data' if os.path.isdir('/mnt/data') else os.getcwd(),
                                         f"poster-{spec['preset']}-{poster.fmt.replace(':', 'x')}.png")
    img.save(out, optimize=True)
    prev = os.path.splitext(out)[0] + '-preview320.png'
    small = img.resize((320, round(320 * img.height / img.width)), Image.LANCZOS)
    small.save(prev)
    report = {'out': out, 'preview_320': prev, 'size': [poster.W, poster.H],
              'waves': poster.waves_on() if poster.p.get('layout') not in ('weekly_schedule', 'youtube_block') else False,
              'fonts': poster.fonts_used, 'warnings': poster.warnings}
    if poster.metrics:
        report['layout_metrics'] = poster.metrics
    return report


def poster_jobs(spec):
    config = load_config(spec)
    requested = resolve_format(spec.get('format') or '', config)
    if requested != 'all':
        return False, [Poster(spec, config)]
    stem, extension = os.path.splitext(spec.get('out') or '')
    backgrounds = spec.get('backgrounds') or {}
    jobs = []
    for fmt in config['formats']['production']:
        output = f"{stem}-{fmt.replace(':', 'x')}{extension or '.png'}" if stem else None
        job = dict(spec, format=fmt, out=output, background=backgrounds.get(fmt) or spec.get('background'))
        jobs.append(Poster(job, config))
    return True, jobs


def compose(spec):
    batch, jobs = poster_jobs(spec)
    reports = [render_output(poster) for poster in jobs]
    result = reports if batch else reports[0]
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return result


def build_prompts(spec):
    batch, jobs = poster_jobs(spec)
    results = []
    shared_code = spec.get('variation_code')
    for poster in jobs:
        if shared_code:
            poster.spec = dict(poster.spec, variation_code=shared_code)
        code, prompt = poster.background_prompt()
        shared_code = code
        results.append({'format': poster.fmt, 'size': [poster.W, poster.H],
                        'variation_code': code, 'prompt': prompt})
    return results if batch else results[0]


if __name__ == '__main__':
    args = sys.argv[1:]
    prompt_only = args[:1] == ['--prompt']
    if prompt_only:
        args = args[1:]
    if len(args) != 1:
        sys.exit('usage: python compose.py [--prompt] spec.json')
    with open(args[0], encoding='utf-8') as fh:
        spec = json.load(fh)
    if prompt_only:
        try:
            result = build_prompts(spec)
        except (KeyError, ValueError) as exc:
            sys.exit(f'Помилка spec: {exc}')
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        compose(spec)
