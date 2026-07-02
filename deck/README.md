# Deck source

`build_deck.js` (not committed in binary form here, see git history) generates
`deck.pptx` via PptxGenJS. The required submission deliverable is the PDF at
the repo root: `../Redrob_Ranker_Approach.pdf`.

To regenerate from the repo root:
```bash
npm install -g pptxgenjs react-icons react react-dom sharp
node deck/build_deck.js
soffice --headless --convert-to pdf deck/deck.pptx --outdir .
mv deck.pdf Redrob_Ranker_Approach.pdf
```
