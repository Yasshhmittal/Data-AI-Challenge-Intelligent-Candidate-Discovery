# Deck source

`build_deck.js` (not committed in binary form here, see git history) generates
`deck.pptx` via PptxGenJS. The required submission deliverable is the PDF at
the repo root: `../Redrob_Ranker_Approach.pdf`.

To regenerate:
```bash
npm install -g pptxgenjs react-icons react react-dom sharp
node build_deck.js
soffice --headless --convert-to pdf deck.pptx
```
