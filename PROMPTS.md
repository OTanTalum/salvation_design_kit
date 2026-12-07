# Промпти для афіш «Спасіння»

Вибирай стиль незалежно від свята й сезону. У перших чотирьох прикладах той самий макет працює з двома візуальними стилями та двома сезонами. `prompt_scene` задає власний сюжет, а `visual_style` — спосіб його зображення.

Промпти нижче створюють чисті фони для подальшої верстки. Дати, місця, заголовки та оригінальний логотип додаються окремо.

**Кінематографічний напрям.** Реальні матеріали, природне спрямоване світло, відчуття відстані й один головний мотив. Для біблійних свят — живописний реалізм, для виїздів і водного хрещення — фотовізуальність.

**Живописний реалізм.** Природні пропорції, м’яка фактура мазка, глибина планів і спрямоване світло.

**Редакційний фотоколаж.** Для Свята подяки реалістичні хліб, колосся й тканина формують передній план. Паперове зерно, натуральні тіні та стримані ботанічні відбитки додають фактуру. Великий заголовок має суцільний перший рядок і контурний другий.

Скопіюй англомовний блок у генератор. Код та параметри в JSON дають той самий промпт через `python tools/compose.py --prompt spec.json`. Код відтворює формулювання промпту. Візуальний результат може відрізнятися між запусками генератора.

## Весняна афіша · кінематографічне фото · 4:5

```text
Create an original full-bleed portrait poster background, aspect ratio 4:5, target canvas 1080 × 1350 px. Visual direction: cinematic editorial photography, physically believable materials, directional light appropriate to the scene, layered depth and subtle film grain, restrained art direction. Scene: natural materials and atmosphere appropriate to the scene; a single flowering pear branch with dew in an orchard, soft spring mist between the trees. Place the focal subject in the right third, bleeding off the right edge. Scale: a medium motif, fully visible. Lighting: soft morning light. Composition: Keep the body lettering area at 8%–68% width and 26%–78% height visually quiet. Keep the footer lettering area at 8%–92% width and 87%–94% height visually quiet. Keep the main lettering zone uniformly light for contrast. Leave a plain light patch in the upper left, at 7%–24% width and 6%–22% height. Colour direction: natural colours appropriate to the scene, with subdued tones around lettering areas. The image is artwork only. Avoid: lettering, digits, signs, watermarks, invented brand marks, illustrated borders, cartoon silhouettes, flat vector cutouts, clip art, sticker shapes, glossy 3D surfaces, heavy HDR, stock-photo poses, distorted anatomy.
```

```json
{
  "preset": "event_community",
  "visual_style": "cinematic",
  "prompt_scene": "a single flowering pear branch with dew in an orchard, soft spring mist between the trees",
  "variation_code": "1-1-1-2"
}
```

## Літня афіша · кінематографічне фото · 4:5

```text
Create an original full-bleed portrait poster background, aspect ratio 4:5, target canvas 1080 × 1350 px. Visual direction: cinematic editorial photography, physically believable materials, directional light appropriate to the scene, layered depth and subtle film grain, restrained art direction. Scene: natural materials and atmosphere appropriate to the scene; tall meadow grasses by a lakeshore, warm summer air and soft distant hills. Place the focal subject in the right third, bleeding off the right edge. Scale: a medium motif, fully visible. Lighting: warm evening light. Composition: Keep the body lettering area at 8%–68% width and 26%–78% height visually quiet. Keep the footer lettering area at 8%–92% width and 87%–94% height visually quiet. Keep the main lettering zone uniformly light for contrast. Leave a plain light patch in the upper left, at 7%–24% width and 6%–22% height. Colour direction: natural colours appropriate to the scene, with subdued tones around lettering areas. The image is artwork only. Avoid: lettering, digits, signs, watermarks, invented brand marks, illustrated borders, cartoon silhouettes, flat vector cutouts, clip art, sticker shapes, glossy 3D surfaces, heavy HDR, stock-photo poses, distorted anatomy.
```

```json
{
  "preset": "event_community",
  "visual_style": "cinematic",
  "prompt_scene": "tall meadow grasses by a lakeshore, warm summer air and soft distant hills",
  "variation_code": "1-1-2-2"
}
```

## Весняна афіша · редакційний фотоколаж · 4:5

```text
Create an original full-bleed portrait poster background, aspect ratio 4:5, target canvas 1080 × 1350 px. Visual direction: textured editorial photocollage, one realistic photographic subject, tactile uncoated paper, restrained letterpress grain and small printmaking accents, believable cast shadows and layered depth. Scene: natural materials and atmosphere appropriate to the scene; a photographed branch of white orchard blossoms with real cast shadows, with small botanical relief prints in muted sage. Place the focal subject in the right third, bleeding off the right edge. Scale: a medium motif, fully visible. Lighting: soft morning light. Composition: Keep the body lettering area at 8%–68% width and 26%–78% height visually quiet. Keep the footer lettering area at 8%–92% width and 87%–94% height visually quiet. Keep the main lettering zone uniformly light for contrast. Leave a plain light patch in the upper left, at 7%–24% width and 6%–22% height. Colour direction: natural colours appropriate to the scene, with subdued tones around lettering areas. The image is artwork only. Avoid: lettering, digits, signs, watermarks, invented brand marks, illustrated borders, cartoon silhouettes, flat vector cutouts, clip art, sticker shapes, glossy 3D surfaces, heavy HDR, stock-photo poses, distorted anatomy.
```

```json
{
  "preset": "event_community",
  "visual_style": "editorial_collage",
  "prompt_scene": "a photographed branch of white orchard blossoms with real cast shadows, with small botanical relief prints in muted sage",
  "variation_code": "1-1-1-2"
}
```

## Літня афіша · редакційний фотоколаж · 4:5

```text
Create an original full-bleed portrait poster background, aspect ratio 4:5, target canvas 1080 × 1350 px. Visual direction: textured editorial photocollage, one realistic photographic subject, tactile uncoated paper, restrained letterpress grain and small printmaking accents, believable cast shadows and layered depth. Scene: natural materials and atmosphere appropriate to the scene; an arrangement of fresh cherries, field flowers and woven linen with real cast shadows and sparse botanical ink impressions. Place the focal subject in the right third, bleeding off the right edge. Scale: a medium motif, fully visible. Lighting: warm evening light. Composition: Keep the body lettering area at 8%–68% width and 26%–78% height visually quiet. Keep the footer lettering area at 8%–92% width and 87%–94% height visually quiet. Keep the main lettering zone uniformly light for contrast. Leave a plain light patch in the upper left, at 7%–24% width and 6%–22% height. Colour direction: natural colours appropriate to the scene, with subdued tones around lettering areas. The image is artwork only. Avoid: lettering, digits, signs, watermarks, invented brand marks, illustrated borders, cartoon silhouettes, flat vector cutouts, clip art, sticker shapes, glossy 3D surfaces, heavy HDR, stock-photo poses, distorted anatomy.
```

```json
{
  "preset": "event_community",
  "visual_style": "editorial_collage",
  "prompt_scene": "an arrangement of fresh cherries, field flowers and woven linen with real cast shadows and sparse botanical ink impressions",
  "variation_code": "1-1-2-2"
}
```

## Церковний виїзд · 4:5

```text
Create an original full-bleed portrait poster background, aspect ratio 4:5, target canvas 1080 × 1350 px. Visual direction: cinematic editorial photography, physically believable materials, directional light appropriate to the scene, layered depth and subtle film grain, restrained art direction. Scene: muted forest greens and warm beige mist, with natural depth between foreground foliage, midground trees and a distant horizon; a path framed by real pines. Place the focal subject in the right third, bleeding off the right edge. Scale: a medium motif, fully visible. Lighting: soft morning backlight through mist. Composition: Concentrate foliage and the focal detail on the right. Make the entire left text column, lower-left copy area and top-left corner softly lit warm mist with almost no details. Keep the body lettering area at 8%–68% width and 26%–78% height visually quiet. Keep the footer lettering area at 8%–92% width and 87%–94% height visually quiet. Keep the main lettering zone uniformly light for contrast. Leave a plain light patch in the upper left, at 7%–24% width and 6%–22% height. Colour direction: bg #FFF4E2, accent #0A392A, muted #A3BF98. The image is artwork only. Avoid: lettering, digits, signs, watermarks, invented brand marks, illustrated borders, cartoon silhouettes, flat vector cutouts, clip art, sticker shapes, glossy 3D surfaces, heavy HDR, stock-photo poses, distorted anatomy.
```

```json
{
  "preset": "outing",
  "theme": "outdoor",
  "variation_code": "1-1-1-2"
}
```

## Свято подяки · 1:1

```text
Create an original full-bleed square poster background, aspect ratio 1:1, target canvas 1080 × 1080 px. Visual direction: textured editorial photocollage, one realistic photographic subject, tactile uncoated paper, restrained letterpress grain and small printmaking accents, believable cast shadows and layered depth. Scene: warm ivory uncoated stock with fine letterpress grain and restrained cocoa, burnt ochre and muted olive ink; a photoreal rustic loaf and wheat ears on woven Ukrainian linen, with a distant tree line and small autumn botanical relief prints. Place the focal subject in a low band along the bottom with sparse botanical accents at the sides. Scale: a medium motif, fully visible. Lighting: warm grazing side light. Composition: Reserve a continuous light cream centre and upper header for the stacked title and event details. Keep foreground objects below the type area. Keep the upper left plain. Keep the header lettering area at 12%–88% width and 10%–16% height visually quiet. Keep the body lettering area at 12%–88% width and 24%–76% height visually quiet. Keep the main lettering zone uniformly light for contrast. Leave a plain light patch in the upper left, at 7%–24% width and 6%–22% height. Colour direction: bg #FFF4E2, accent #D4693A, muted #ECC466. The image is artwork only. Avoid: lettering, digits, signs, watermarks, invented brand marks, illustrated borders, cartoon silhouettes, flat vector cutouts, clip art, sticker shapes, glossy 3D surfaces, heavy HDR, stock-photo poses, distorted anatomy.
```

```json
{
  "preset": "harvest",
  "variation_code": "1-1-1-2"
}
```

## Преображення · 1:1

```text
Create an original full-bleed square poster background, aspect ratio 1:1, target canvas 1080 × 1080 px. Visual direction: cinematic painterly realism, believable physical forms, atmospheric perspective, natural directional light, subtle brush texture and controlled contrast. Scene: layers of slate-blue mountains, natural cloud banks and a luminous pale sky; a stony mountain path leading up the central axis toward radiant light breaking through clouds; bright sky in the upper half for the title; a darker mountain slope in the lower part. Place the focal subject in the lower central axis, with the mountain summit below the main title area. Scale: a medium motif, fully visible. Lighting: warm directional light through layered clouds. Composition: Keep the upper-middle title and date area pale and smooth, with dark quiet rock and mist behind the small verse footer. Leave a softly lit quiet top-left corner. Keep the header lettering area at 12%–88% width and 10%–16% height visually quiet. Keep the body lettering area at 12%–88% width and 24%–76% height visually quiet. Keep the footer lettering area at 12%–88% width and 80%–92% height visually quiet. Keep the main lettering zone uniformly light for contrast. Leave a plain light patch in the upper left, at 7%–24% width and 6%–22% height. Colour direction: bg #FFF4E2, accent #103447, muted #DCAA52. The image is artwork only. Avoid: lettering, digits, signs, watermarks, invented brand marks, illustrated borders, cartoon silhouettes, flat vector cutouts, clip art, sticker shapes, glossy 3D surfaces, heavy HDR, stock-photo poses, distorted anatomy.
```

```json
{
  "preset": "biblical_feast",
  "variant": "transfiguration",
  "variation_code": "1-1-1-2"
}
```

## Трійця · 9:16

```text
Create an original full-bleed story poster background, aspect ratio 9:16, target canvas 1080 × 1920 px. Visual direction: cinematic painterly realism, believable physical forms, atmospheric perspective, natural directional light, subtle brush texture and controlled contrast. Scene: luminous pearl and slate-blue cloud layers with warm natural volumetric light; a small gathering in textured linen robes seen from behind in the lower left, with small points of warm flame and a shaft of light entering from above. Place the focal subject in the lower-left half with light entering from above. Scale: a medium motif, fully visible. Lighting: warm directional light through layered clouds. Composition: Keep the right-hand column pale, even and free from figures or sharp cloud edges for dark type. Leave the top left softly lit and empty. Keep the body lettering area at 42%–92% width and 36%–83% height visually quiet. Keep the main lettering zone uniformly light for contrast. Keep essential details away from the upper 12% and lower 17%. Leave a plain light patch in the upper left, at 7%–24% width and 12%–28% height. Colour direction: bg #FFF4E2, accent #103447, muted #DCAA52. The image is artwork only. Avoid: lettering, digits, signs, watermarks, invented brand marks, illustrated borders, cartoon silhouettes, flat vector cutouts, clip art, sticker shapes, glossy 3D surfaces, heavy HDR, stock-photo poses, distorted anatomy.
```

```json
{
  "preset": "biblical_feast",
  "variant": "pentecost",
  "format": "9:16",
  "variation_code": "1-1-1-2"
}
```

## Вознесіння · 16:9

```text
Create an original full-bleed landscape poster background, aspect ratio 16:9, target canvas 1920 × 1080 px. Visual direction: cinematic painterly realism, believable physical forms, atmospheric perspective, natural directional light, subtle brush texture and controlled contrast. Scene: luminous pearl and slate-blue cloud layers with warm natural volumetric light; Christ seen from behind in softly lit linen, rising amid layered clouds on the left, with a small white dove offset from the figure. Place the focal subject in the lower-left half with light entering from above. Scale: a medium motif, fully visible. Lighting: warm directional light through layered clouds. Composition: Keep the right-hand column pale, even and free from figures or sharp cloud edges for dark type. Leave the top left softly lit and empty. Keep the body lettering area at 58%–94% width and 20%–86% height visually quiet. Keep the main lettering zone uniformly light for contrast. Leave a plain light patch in the upper left, at 7%–24% width and 6%–22% height. Colour direction: bg #FFF4E2, accent #103447, muted #DCAA52. The image is artwork only. Avoid: lettering, digits, signs, watermarks, invented brand marks, illustrated borders, cartoon silhouettes, flat vector cutouts, clip art, sticker shapes, glossy 3D surfaces, heavy HDR, stock-photo poses, distorted anatomy.
```

```json
{
  "preset": "biblical_feast",
  "variant": "ascension",
  "variation_code": "1-1-1-2"
}
```

## Водне хрещення · 16:9

```text
Create an original full-bleed landscape poster background, aspect ratio 16:9, target canvas 1920 × 1080 px. Visual direction: cinematic editorial photography, physically believable materials, directional light appropriate to the scene, layered depth and subtle film grain, restrained art direction. Scene: deep navy water photographed at the waterline with realistic reflections, a softly hazed horizon and fine film grain; a rolling wave rising on the right and tapering toward the centre. Place the focal subject in the right edge and lower foreground. Scale: a medium motif, fully visible. Lighting: cool predawn ambient light with subtle backlighting. Composition: Keep the middle and footer deep blue and low-contrast for white type, with reflections concentrated away from lettering. Leave the top-left corner dark and clear. Keep the header lettering area at 20%–80% width and 8%–15% height visually quiet. Keep the body lettering area at 20%–80% width and 20%–78% height visually quiet. Keep the footer lettering area at 20%–80% width and 80%–93% height visually quiet. Keep the main lettering zone uniformly dark for contrast. Leave a plain dark patch in the upper left, at 7%–24% width and 6%–22% height. Colour direction: bg #022233, accent #348FE3, muted #FFF4E2. The image is artwork only. Avoid: lettering, digits, signs, watermarks, invented brand marks, illustrated borders, cartoon silhouettes, flat vector cutouts, clip art, sticker shapes, glossy 3D surfaces, heavy HDR, stock-photo poses, distorted anatomy.
```

```json
{
  "preset": "baptism",
  "variation_code": "1-1-1-2"
}
```

## Різдвяне богослужіння · 16:9

```text
Create an original full-bleed landscape poster background, aspect ratio 16:9, target canvas 1920 × 1080 px. Visual direction: cinematic editorial photography, physically believable materials, directional light appropriate to the scene, layered depth and subtle film grain, restrained art direction. Scene: deep evergreen and emerald in natural low light with subtle paper or film texture; one realistic brass star lantern resting among dark pine needles. Place the focal subject in the lower-right and far upper-right edges. Scale: a medium motif, fully visible. Lighting: soft candlelit chiaroscuro. Composition: Leave the central evergreen field and top-left corner dark and even for cream lettering and branding. Keep the body lettering area at 20%–80% width and 20%–78% height visually quiet. Keep the footer lettering area at 20%–80% width and 80%–93% height visually quiet. Keep the main lettering zone uniformly dark for contrast. Leave a plain dark patch in the upper left, at 7%–24% width and 6%–22% height. Also leave a small uncluttered patch just below the centred headline. Colour direction: bg #1F5140, accent #C9A55C, muted #C9A55C. The image is artwork only. Avoid: lettering, digits, signs, watermarks, invented brand marks, illustrated borders, cartoon silhouettes, flat vector cutouts, clip art, sticker shapes, glossy 3D surfaces, heavy HDR, stock-photo poses, distorted anatomy.
```

```json
{
  "preset": "christmas",
  "variation_code": "2-1-1-2"
}
```

## Передріздвяна подія · 4:5

```text
Create an original full-bleed portrait poster background, aspect ratio 4:5, target canvas 1080 × 1350 px. Visual direction: cinematic editorial photography, physically believable materials, directional light appropriate to the scene, layered depth and subtle film grain, restrained art direction. Scene: deep night blue (#103447) atmosphere with soft warm golden light (#C9A55C); a distant road leading toward Bethlehem under a restrained starry sky, framed as a cinematic night landscape, with natural stone and atmospheric haze. Place the focal subject in the right third. Scale: a small delicate motif with lots of empty space. Lighting: warm evening light. Composition: keep the left 60% of the image calm and empty from the top edge down to about 85% height; put the main motif on the right side and lower right Keep the body lettering area at 8%–68% width and 26%–78% height visually quiet. Keep the footer lettering area at 8%–92% width and 87%–94% height visually quiet. Keep the main lettering zone uniformly dark for contrast. Leave a plain dark patch in the upper left, at 7%–24% width and 6%–22% height. Colour direction: bg #103447, accent #C9A55C, muted #DCAA52. The image is artwork only. Avoid: lettering, digits, signs, watermarks, invented brand marks, illustrated borders, cartoon silhouettes, flat vector cutouts, clip art, sticker shapes, glossy 3D surfaces, heavy HDR, stock-photo poses, distorted anatomy.
```

```json
{
  "preset": "event_community",
  "theme": "advent",
  "variation_code": "4-1-2-3"
}
```
