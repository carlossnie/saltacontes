Synthetic phone photos of a page (made for the OCR checks, no child's writing): a storybook page with a drawing, a
ruled notebook page tilted 6°, a page tilted 9°, each with uneven light, a hand's shadow, noise, blur and JPEG.
`foto-*.jpg` are the photos; `*.png` are the same photos after the phone's cleanup (`movil/nucli/lletra.js`
`prepara`), as the server receives them. `textos.json` holds what each page says.
`scripts/check_ocr_foto.py` runs the photos through the real cleanup in Chromium and the server's reader.
