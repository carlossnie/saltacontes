# Vídeo de reserva de Saltacontes

El vídeo mostra una lectura d’«El drac petit», l’arribada de la nena al bosc, una pista en ucraïnès i un drac que vola per sobre del castell a partir d’una frase escrita. La veu de Matxa fa de lectora a la captura. Els subtítols en català permeten seguir el vídeo amb el so apagat.

## Preparar el vídeo

Amb Node.js 22 o superior, des de l’arrel del repositori:

```sh
cd video
npm install
npm run render:pla-b
```

El fitxer queda a `video/out/pla-b.mp4` (1080p). Remotion pot descarregar Chromium i les eines de codificació en el primer renderitzat. Les captures i els recursos visuals ja són al repositori i el renderitzat funciona amb el servidor de Saltacontes aturat. Deseu una còpia del fitxer abans de la presentació per poder-lo reproduir sense connexió. Si cal incloure un enllaç a la fitxa de tancament, compartiu el vídeo com a **no llistat**.

## Repetir la captura original

El guió de captura correspon a la versió de Llegir que avançava frase a frase. Per repetir aquella captura, feu servir la revisió `1d6f1b0` en un directori de treball separat i engegueu-hi el servidor local amb els models AINA. Amb Python i FFmpeg al PATH, executeu des de l’arrel d’aquell directori:

```sh
python -m pip install playwright
python -m playwright install chromium
python video/scripts/capture_pla_b.py http://127.0.0.1:8000
```

Feu servir el port que indica `python scripts/serve.py`. El guió genera les dues captures i els temps dels subtítols. El perfil de la demo fa servir l’ucraïnès com a llengua de casa i l’entrada del micròfon es genera amb Matxa. El text dels subtítols és a `src/conte/pla-b/copy.ts`.

Per capturar la interfície actual de Llegir, adapteu el guió perquè completi totes les frases de cada pàgina. La captura original mostra les paraules reconegudes en acabar de llegir.
