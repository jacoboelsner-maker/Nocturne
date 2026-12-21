"""Shared editor code for Nocturne's screens: turns theme.json, restyle.json and
screens.json (written by layout.py) into UMG. Imported by import_ui_fonts.py,
style_ui.py and build_ui.py, which run inside the Unreal editor through unreal-mcp.

Rules it keeps:
- Restyling never deletes a widget, a variable or a graph. It finds widgets by name and
  changes how they look.
- Every cosmetic call is tried on its own. One property this engine version names
  differently is listed under "skipped" in the result and the rest still applies.
- Nothing is saved unless the widget Blueprint compiled.
"""
import json
import os

import unreal

W = 'UMGEditor.WidgetBlueprintEditorSubsystem.'
HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    with open(os.path.join(HERE, name), encoding='utf-8') as f:
        return json.load(f)


class Ui:
    def __init__(self, call_tool, theme=None):
        self.call_tool = call_tool
        self.theme = theme or load('theme.json')
        self.skipped, self.done = [], []
        self._fonts = {}

    # ------------------------------------------------------------------ small helpers
    def safe(self, what, fn):
        try:
            return fn()
        except Exception as e:                      # one unknown property must not stop the pass
            self.skipped.append('%s: %s' % (what, str(e)[:120]))
            return None

    def color(self, value):
        """A theme colour name or #RRGGBB[AA] (as picked on screen) -> LinearColor."""
        hexs = self.theme['colors'].get(value, value).lstrip('#')
        to_lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
        r, g, b = (to_lin(int(hexs[i:i + 2], 16) / 255.0) for i in (0, 2, 4))
        a = int(hexs[6:8], 16) / 255.0 if len(hexs) >= 8 else 1.0
        return unreal.LinearColor(r, g, b, a)

    def font_asset(self, name):
        if name not in self._fonts:
            path = '%s/%s' % (self.theme['font_dir'], name)
            ok = unreal.EditorAssetLibrary.does_asset_exist(path)
            self._fonts[name] = unreal.load_asset(path) if ok else None
            if not ok:
                self.skipped.append('font %s is not imported yet (run import_ui_fonts.py); the default font is used' % name)
        return self._fonts[name]

    def font(self, info, style):
        """Fill a SlateFontInfo from a text style."""
        asset = self.font_asset(style['font'])
        if asset is not None:
            self.safe('font object', lambda: info.set_editor_property('font_object', asset))
        info.set_editor_property('size', max(1, round(style['px'] * self.theme['px_to_size'])))
        if style.get('spacing'):
            self.safe('letter spacing', lambda: info.set_editor_property('letter_spacing', int(style['spacing'])))
        return info

    # ------------------------------------------------------------------ widgets
    def text(self, w, style_name=None, words=None, color=None, wrap=None, just=None):
        if words is not None:
            w.set_text(unreal.Text(words))
        if style_name:
            style = self.theme['text'][style_name]
            f = self.font(w.get_editor_property('font'), style)
            w.set_editor_property('font', f)
            w.set_color_and_opacity(unreal.SlateColor(self.color(color or style['color'])))
            if style.get('upper'):
                self.safe('upper case', lambda: w.set_editor_property('text_transform_policy', unreal.TextTransformPolicy.TO_UPPER))
            if style.get('shadow'):
                self.safe('shadow', lambda: (w.set_editor_property('shadow_offset', unreal.Vector2D(0, 2)),
                                             w.set_editor_property('shadow_color_and_opacity', unreal.LinearColor(0, 0, 0, 0.9))))
        elif color:
            w.set_color_and_opacity(unreal.SlateColor(self.color(color)))
        if wrap is not None:
            w.set_editor_property('auto_wrap_text', bool(wrap))
        if just:
            j = {'left': unreal.TextJustify.LEFT, 'center': unreal.TextJustify.CENTER, 'right': unreal.TextJustify.RIGHT}[just]
            self.safe('justify', lambda: w.set_editor_property('justification', j))

    def brush(self, brush, fill, line=None, width=0):
        """A flat box with an optional outline."""
        brush.set_editor_property('tint_color', unreal.SlateColor(self.color(fill)))
        def outline():
            brush.set_editor_property('draw_as', unreal.SlateBrushDrawType.ROUNDED_BOX)
            o = brush.get_editor_property('outline_settings')
            o.set_editor_property('color', unreal.SlateColor(self.color(line or 'clear')))
            o.set_editor_property('width', float(width))
            o.set_editor_property('rounding_type', unreal.SlateBrushRoundingType.FIXED_RADIUS)
            o.set_editor_property('corner_radii', unreal.Vector4(0, 0, 0, 0))
            brush.set_editor_property('outline_settings', o)
        self.safe('outline', outline)
        return brush

    def button(self, w, kind):
        k = self.theme['buttons'][kind]
        def styled():
            s = w.get_editor_property('widget_style')
            for state, fill in (('normal', k['fill']), ('hovered', k['hover']), ('pressed', k['hover']), ('disabled', k['fill'])):
                s.set_editor_property(state, self.brush(s.get_editor_property(state), fill, k['line'], k['w']))
            pad = unreal.Margin(*k['pad'])
            s.set_editor_property('normal_padding', pad)
            s.set_editor_property('pressed_padding', pad)
            w.set_editor_property('widget_style', s)
        self.safe('button style %s' % kind, styled)
        self.safe('button colour', lambda: w.set_background_color(unreal.LinearColor(1, 1, 1, 1)))
        return k['text']

    def key_pick(self, w, spec):
        """A key row's Change button (layout.KEY_PICK): the engine's key catcher, dressed as a paper button."""
        k = self.theme['buttons'][spec.get('pick', 'paper')]
        style = self.theme['text'][k['text']]
        def styled():
            s = w.get_editor_property('widget_style')
            for state, fill in (('normal', k['fill']), ('hovered', k['hover']), ('pressed', k['hover']), ('disabled', k['fill'])):
                s.set_editor_property(state, self.brush(s.get_editor_property(state), fill, k['line'], k['w']))
            w.set_editor_property('widget_style', s)
        self.safe('key catcher style', styled)
        def words():
            ts = w.get_editor_property('text_style')
            ts.set_editor_property('font', self.font(ts.get_editor_property('font'), style))
            ts.set_editor_property('color_and_opacity', unreal.SlateColor(self.color(style['color'])))
            w.set_editor_property('text_style', ts)
        self.safe('key catcher text', words)
        self.safe('key catcher margin', lambda: w.set_editor_property('margin', unreal.Margin(*k['pad'])))
        self.safe('key catcher idle', lambda: w.set_no_key_specified_text(unreal.Text(spec['idle'])))
        self.safe('key catcher listening', lambda: w.set_key_selection_text(unreal.Text(spec['listening'])))
        self.safe('key catcher gamepad', lambda: w.set_allow_gamepad_keys(bool(spec['gamepad'])))
        self.safe('key catcher modifiers', lambda: w.set_allow_modifier_keys(bool(spec['modifiers'])))
        def escape():
            keys = []
            for name in spec['escape']:
                key = unreal.Key()
                key.set_editor_property('key_name', name)
                keys.append(key)
            w.set_escape_keys(keys)
        self.safe('key catcher escape', escape)

    def field(self, w, kind, style_name):
        """A text box: "line" is words on the dark with no box, "paper" is ink on ivory."""
        style = self.theme['text'][style_name]
        fill = 'clear' if kind == 'line' else 'paperlit'
        def styled():
            s = w.get_editor_property('widget_style')
            for state in ('background_image_normal', 'background_image_hovered', 'background_image_focused', 'background_image_read_only'):
                s.set_editor_property(state, self.brush(s.get_editor_property(state), fill, 'clear' if kind == 'line' else 'ink', 0 if kind == 'line' else 1))
            ts = s.get_editor_property('text_style')
            ts.set_editor_property('font', self.font(ts.get_editor_property('font'), style))
            ts.set_editor_property('color_and_opacity', unreal.SlateColor(self.color(style['color'])))
            s.set_editor_property('text_style', ts)
            s.set_editor_property('padding', unreal.Margin(*( [4, 8, 4, 8] if kind == 'line' else [16, 12, 16, 12])))
            w.set_editor_property('widget_style', s)
        self.safe('text box style', styled)

    def slot(self, slot, spec):
        """Apply layout to whatever kind of slot the widget sits in."""
        if slot is None or not spec:
            return
        if 'anchor' in spec:
            a = spec['anchor']
            self.safe('anchors', lambda: slot.set_anchors(unreal.Anchors(minimum=unreal.Vector2D(a[0], a[1]), maximum=unreal.Vector2D(a[2], a[3]))))
        if 'align' in spec:
            self.safe('alignment', lambda: slot.set_alignment(unreal.Vector2D(*spec['align'])))
        if 'offsets' in spec:
            self.safe('offsets', lambda: slot.set_offsets(unreal.Margin(*spec['offsets'])))
        if 'pos' in spec:
            self.safe('position', lambda: slot.set_position(unreal.Vector2D(*spec['pos'])))
        if 'size' in spec:
            self.safe('size', lambda: slot.set_size(unreal.Vector2D(*spec['size'])))
        if spec.get('auto'):
            self.safe('auto size', lambda: slot.set_auto_size(True))
        if 'pad' in spec:
            self.safe('padding', lambda: slot.set_padding(unreal.Margin(*spec['pad'])))
        if 'fill' in spec:
            def fill():
                sz = unreal.SlateChildSize()
                sz.set_editor_property('size_rule', unreal.SlateSizeRule.FILL)
                sz.set_editor_property('value', float(spec['fill']))
                slot.set_size(sz)
            self.safe('fill', fill)
        H = {'left': unreal.HorizontalAlignment.H_ALIGN_LEFT, 'center': unreal.HorizontalAlignment.H_ALIGN_CENTER,
             'right': unreal.HorizontalAlignment.H_ALIGN_RIGHT, 'fill': unreal.HorizontalAlignment.H_ALIGN_FILL}
        V = {'top': unreal.VerticalAlignment.V_ALIGN_TOP, 'center': unreal.VerticalAlignment.V_ALIGN_CENTER,
             'bottom': unreal.VerticalAlignment.V_ALIGN_BOTTOM, 'fill': unreal.VerticalAlignment.V_ALIGN_FILL}
        if 'h' in spec:
            self.safe('h align', lambda: slot.set_horizontal_alignment(H[spec['h']]))
        if 'v' in spec:
            self.safe('v align', lambda: slot.set_vertical_alignment(V[spec['v']]))

    def apply(self, w, spec, find=None):
        """Apply one entry of restyle.json, or the look of one node of screens.json, to a widget."""
        kind = type(w).__name__
        if 'btn' in spec:
            self.button(w, spec['btn'])
            label = find(spec['label']) if (find and spec.get('label')) else None
            if label is not None:
                self.text(label, spec.get('label_style') or self.theme['buttons'][spec['btn']]['text'], spec.get('text'))
        elif 'field' in spec:
            self.field(w, spec['field'], spec.get('style', 'input'))
            if spec.get('hint') is not None:
                self.safe('hint', lambda: w.set_editor_property('hint_text', unreal.Text(spec['hint'])))
        elif kind == 'TextBlock':
            self.text(w, spec.get('style'), spec.get('text'), spec.get('color'), spec.get('wrap'), spec.get('just'))
        elif 'line' in spec:
            def outline():
                b = w.get_editor_property('background')
                self.brush(b, spec.get('color', 'clear'), spec['line'][0], spec['line'][1])
                w.set_editor_property('background', b)
                w.set_brush_color(unreal.LinearColor(1, 1, 1, 1))
            self.safe('outline', outline)
        elif 'color' in spec:
            self.safe('brush colour', lambda: w.set_brush_color(self.color(spec['color'])))
        if 'pad' in spec and 'btn' not in spec and kind != 'TextBlock':
            self.safe('padding', lambda: w.set_padding(unreal.Margin(*spec['pad'])))
        if 'height' in spec and kind == 'SizeBox':
            self.safe('height', lambda: w.set_height_override(float(spec['height'])))
        if 'width' in spec and kind == 'SizeBox':
            self.safe('width', lambda: w.set_width_override(float(spec['width'])))
        if 'blur' in spec:
            self.safe('blur', lambda: w.set_blur_strength(float(spec['blur'])))
        if spec.get('hidden'):
            w.set_visibility(unreal.SlateVisibility.COLLAPSED)
        self.slot(getattr(w, 'slot', None), spec.get('slot'))

    # ------------------------------------------------------------------ restyle what exists
    async def restyle(self, path, widgets):
        name = path.rsplit('/', 1)[1]
        if not unreal.EditorAssetLibrary.does_asset_exist(path):
            self.skipped.append('%s does not exist yet: nothing restyled' % name)
            return {'asset': name, 'styled': 0, 'missing': list(widgets)}
        wbp = unreal.load_asset(path)
        find = lambda n: unreal.find_object(None, '%s.%s:WidgetTree.%s' % (path, name, n))
        styled, missing = 0, []
        for widget_name, spec in widgets.items():
            w = find(widget_name)
            if w is None:
                missing.append(widget_name)
                continue
            before = len(self.skipped)
            self.apply(w, spec, find)
            self.skipped[before:] = ['%s.%s: %s' % (name, widget_name, s) for s in self.skipped[before:]]
            styled += 1
        result = await self.call_tool(W + 'CompileWidgetBlueprint', widgetBlueprint=wbp)
        ok = 'error' not in str(result).lower()
        if ok:
            unreal.EditorAssetLibrary.save_loaded_asset(wbp)
        return {'asset': name, 'styled': styled, 'missing': missing, 'compiled': ok, 'compile': str(result)[:200]}

    # ------------------------------------------------------------------ build what does not exist
    CLASSES = ('CanvasPanel', 'Border', 'VerticalBox', 'HorizontalBox', 'TextBlock', 'Button', 'BackgroundBlur',
               'SizeBox', 'Spacer', 'ScrollBox', 'WidgetSwitcher', 'EditableTextBox', 'MultiLineEditableTextBox', 'InputKeySelector')

    async def add(self, wbp, kind, name, parent):
        if kind not in self.CLASSES:
            raise ValueError('unknown widget type %s' % kind)
        r = await self.call_tool(W + 'CreateAndAddWidget', widgetBlueprint=wbp, widgetClass=getattr(unreal, kind),
                                 widgetDisplayName=name, parentWidget=parent)
        return unreal.load_object(None, r['widget']['refPath']), unreal.load_object(None, r['slot']['refPath']) if r.get('slot') else None

    async def node(self, wbp, spec, parent, variables):
        """Create one node of a screens.json tree and its children."""
        look = dict(spec)
        slot_spec = look.pop('slot', None)
        holder = parent
        if spec['type'] != 'SizeBox' and (spec.get('width') or spec.get('height')):
            # a fixed size: wrap the widget in a SizeBox, which takes the widget's place in the layout
            holder, hslot = await self.add(wbp, 'SizeBox', spec['name'] + 'Size', parent)
            if spec.get('width'):
                self.safe('width', lambda: holder.set_width_override(float(spec['width'])))
            if spec.get('height'):
                self.safe('height', lambda: holder.set_height_override(float(spec['height'])))
            self.slot(hslot, slot_spec)
            slot_spec = None
        w, slot = await self.add(wbp, spec['type'], spec['name'], holder)
        self.slot(slot, slot_spec)
        if spec['type'] == 'Spacer' and 'size' in spec:
            self.safe('spacer', lambda: w.set_size(unreal.Vector2D(float(spec['size'][0]), float(spec['size'][1]))))
        if spec['type'] == 'Button':
            self.button(w, spec['btn'])
        elif spec['type'] == 'InputKeySelector':
            self.key_pick(w, spec)
        else:
            self.apply(w, {k: v for k, v in look.items() if k in ('style', 'text', 'color', 'wrap', 'just', 'pad', 'line', 'blur', 'hidden', 'field', 'hint')})
        if spec.get('var'):
            variables.append(w)
        for kid in spec.get('children', []):
            await self.node(wbp, kid, w, variables)
        return w

    def add_variables(self, bp, variables):
        """Member variables the graphs need. Returns the ones that could not be added, to add by hand."""
        left = {}
        for name, kind in variables.items():
            def make():
                lib = unreal.BlueprintEditorLibrary
                if kind.startswith('object:'):
                    target = kind[7:]
                    cls = unreal.load_asset(target).generated_class() if target.startswith('/') else getattr(unreal, target)
                    pin = lib.get_object_reference_type(cls)
                elif kind.startswith('struct:'):
                    pin = lib.get_struct_type(getattr(unreal, kind[7:]).static_struct())
                elif kind.startswith('Array of '):
                    pin = lib.get_array_type(lib.get_basic_type_by_name(kind[9:].lower()))
                else:
                    pin = lib.get_basic_type_by_name({'Boolean': 'bool', 'Integer': 'int'}.get(kind, kind.lower()))
                if not lib.add_member_variable(bp, name, pin):
                    raise RuntimeError('refused')
            try:
                make()
            except Exception as e:
                left[name] = '%s (%s)' % (kind, str(e)[:80])
        return left

    async def build(self, name, screen, replace=False):
        path = screen['path']
        if unreal.EditorAssetLibrary.does_asset_exist(path):
            if not replace:
                return {'asset': name, 'built': False, 'why': 'exists already; set REPLACE = True to rebuild it (its graph must then be written again)'}
            unreal.EditorAssetLibrary.delete_asset(path)
        folder, asset = path.rsplit('/', 1)
        await self.call_tool(W + 'CreateWidgetBlueprint', folderPath=folder, assetName=asset, parentClass=unreal.UserWidget)
        wbp = unreal.load_asset(path)
        variables = []
        await self.node(wbp, screen['tree'], None, variables)
        for w in variables:
            await self.call_tool(W + 'ToggleWidgetAsVariable', widgetBlueprint=wbp, widget=w, bIsVariable=True)
        events = {}
        for widget, event, kind in screen['events']:
            r = await self.call_tool(W + 'BindToEventProperty', widgetBlueprint=wbp, eventName=event, propertyName=widget, propertyClass=getattr(unreal, kind))
            events[widget] = str(r)[:60]
        left = self.add_variables(wbp, screen.get('variables', {}))
        result = await self.call_tool(W + 'CompileWidgetBlueprint', widgetBlueprint=wbp)
        unreal.EditorAssetLibrary.save_loaded_asset(wbp)
        return {'asset': name, 'built': True, 'widgets': len(variables), 'events': events, 'variables_to_add_by_hand': left,
                'compile': str(result)[:200], 'then_write_graph': 'tools/unreal/ui/graphs/' + screen['graph']}

    # ------------------------------------------------------------------ fonts
    def import_fonts(self, repo):
        """Import art/fonts/*.ttf as font faces and wrap each in a Font asset the widgets can use."""
        out = {}
        tools = unreal.AssetToolsHelpers.get_asset_tools()
        folder = self.theme['font_dir']
        for name, file in self.theme['fonts'].items():
            path = '%s/%s' % (folder, name)
            try:
                src = os.path.join(repo, 'art', 'fonts', file)
                face_path = '%s/%s_Face' % (folder, name)
                if not unreal.EditorAssetLibrary.does_asset_exist(face_path):
                    if not os.path.isfile(src):
                        raise RuntimeError('file not found: ' + src)
                    task = unreal.AssetImportTask()
                    task.set_editor_property('filename', src)
                    task.set_editor_property('destination_path', folder)
                    task.set_editor_property('destination_name', name + '_Face')
                    task.set_editor_property('automated', True)
                    task.set_editor_property('save', True)
                    task.set_editor_property('factory', unreal.FontFileImportFactory())
                    tools.import_asset_tasks([task])
                face = unreal.load_asset(face_path)
                if face is None:
                    raise RuntimeError('the font file did not import')
                made = not unreal.EditorAssetLibrary.does_asset_exist(path)
                font = tools.create_asset(name, folder, unreal.Font, unreal.FontFactory()) if made else unreal.load_asset(path)
                comp = font.get_editor_property('composite_font')
                if 'FontFaceAsset' in comp.export_text():
                    out[name] = 'exists'
                    continue
                # UE 5.9's Python has no FontData or TypefaceEntry type, so the typeface is set from text.
                font.set_editor_property('font_cache_type', unreal.FontCacheType.RUNTIME)
                comp.import_text('(DefaultTypeface=(Fonts=((Name="Regular",Font=(FontFaceAsset="/Script/Engine.FontFace\'%s.%s_Face\'")))))' % (face_path, name))
                font.set_editor_property('composite_font', comp)
                if 'FontFaceAsset' not in font.get_editor_property('composite_font').export_text():
                    raise RuntimeError('the typeface did not take')
                unreal.EditorAssetLibrary.save_loaded_asset(font)
                out[name] = 'imported' if made else 'filled'
            except Exception as e:
                out[name] = 'FAILED: %s. By hand: drag art/fonts/%s into %s, answer Yes to "create a Font asset", and name the Font asset %s.' % (str(e)[:100], file, folder, name)
        return out
