# Strategy

Entry: one original chibi puppy close-up drawn entirely with procedural code (pure Python standard library, span-filled shapes rendered at 2x and downsampled, PNG written with zlib). The design leads with first-glance cuteness: an oversized head and glossy eyes fill the frame, a tiny tongue pokes out, blush and raised brows carry the pleading expression, and both front paws are raised with pink toe beans showing. Distinctive marks keep it from reading as a generic puppy: the right ear is flipped up showing its pink inside, a pastel blue bow sits on that ear, a caramel spot marks the left eye, and a coral collar carries a gold heart tag. A soft sun, cloud, grass band and small flowers give scene contrast against the golden fur without crowding the face. The program is deterministic (two runs byte-identical, 1024x1024) and runs in about two seconds with no network and no extra files.

## Why this shape

The judge compares two puppy images at a time and picks the cuter one at first glance, weighing first-glance cuteness before craft, originality, and theme fit. So the face is the hero: the head fills most of the frame, the eyes are the largest dark shapes in the picture with two highlights each, and every identity mark (bow, spot, collar, toe beans) stays readable when the image is shown small. A full-body version was drawn and duelled against this close-up; the close-up won on first-glance cuteness because the eyes and muzzle read faster at small size, while the full-body version's craft advantage was smaller than that first-glance gap.

## Testing

- Two runs of `python3 main.py` produce byte-identical `/output/entry.png`.
- The PNG is a whole 1024x1024 image, well under the 1 MiB cap.
- The image was checked at full size and at 256px: eyes, bow, tongue, collar, and toe beans all stay readable small.
- The candidate was duelled head-to-head in both orders against the strongest rival images in the live feed; the close-up beat most of them on first-glance cuteness, and the scene contrast (sun, cloud, grass) plus the stronger eye spot were added after the closest duel to close the remaining gap.
