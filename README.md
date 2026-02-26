# PDF to Word Editable Equation Converter

Convert PDF math formulas into **editable Microsoft Word Equations (OMML)**  
Not images. Not plain text. Real Word Equation objects.

---

# 🎯 Goal

Input:
PDF containing math formulas

Output:
`.docx` file where equations:
- Can be clicked
- Can be edited
- Are native Word Equations
- Not images

---

# 🧠 Architecture

Pipeline:

PDF → Image → Math OCR → LaTeX → Pandoc → DOCX (OMML)

Explanation:

1. Extract PDF page as image
2. Run Math OCR (Pix2Tex) → produce LaTeX
3. Convert LaTeX → DOCX using Pandoc
4. Pandoc generates OMML (Word Equation format)

---

# 🛠 Requirements

Install:

- Node.js (v18+ recommended)
- Python 3.10+
- Pandoc
- Git

---

# 📦 Installation

## 1️⃣ Clone project

```bash
git clone https://github.com/yourname/pdf-equation-converter.git
cd pdf-equation-converter
```

## 2️⃣ Install Node dependencies

```bash
npm install pdfjs-dist canvas
```

## 3️⃣ Install Python dependencies

```bash
pip install pix2tex[gui]
```

## 4️⃣ Install Pandoc

Download and install from:
https://pandoc.org/installing.html

Verify installation:

```bash
pandoc --version
```

---

# 📁 Project Structure

```
pdf-equation-converter/
│
├── server/
│   ├── index.js
│   ├── pdfToImage.js
│
├── python/
│   ├── math_ocr.py
│
├── temp/
│
├── sample.pdf
└── package.json
```

---

# 🧾 Step 1 — Convert PDF to Image

Create:

`server/pdfToImage.js`

```javascript
const fs = require("fs");
const { createCanvas } = require("canvas");
const pdfjsLib = require("pdfjs-dist/legacy/build/pdf");

async function pdfToImage(path) {
    const data = new Uint8Array(fs.readFileSync(path));
    const pdf = await pdfjsLib.getDocument({ data }).promise;
    const page = await pdf.getPage(1);

    const viewport = page.getViewport({ scale: 2.0 });
    const canvas = createCanvas(viewport.width, viewport.height);
    const context = canvas.getContext("2d");

    await page.render({
        canvasContext: context,
        viewport: viewport,
    }).promise;

    const buffer = canvas.toBuffer("image/png");
    fs.writeFileSync("./temp/page.png", buffer);
}

module.exports = pdfToImage;
```

---

# 🤖 Step 2 — Math OCR (Image → LaTeX)

Create:

`python/math_ocr.py`

```python
from pix2tex.cli import LatexOCR
import sys

img_path = sys.argv[1]

model = LatexOCR()
latex = model(img_path)

print(latex)
```

Test manually:

```bash
python python/math_ocr.py temp/page.png
```

Example output:

```
\int x^2 dx
```

---

# 📄 Step 3 — LaTeX → Word (OMML)

Pandoc will automatically convert LaTeX into Word Equation format (OMML).

Example:

```bash
echo "\int x^2 dx" | pandoc -f latex -o result.docx
```

The result.docx file will contain editable equation.

---

# 🚀 Step 4 — Combine Everything

Create:

`server/index.js`

```javascript
const pdfToImage = require("./pdfToImage");
const { exec } = require("child_process");

async function run() {
    console.log("Converting PDF to image...");
    await pdfToImage("./sample.pdf");

    console.log("Running Math OCR...");
    exec("python python/math_ocr.py temp/page.png", (err, stdout) => {
        if (err) {
            console.error(err);
            return;
        }

        const latex = stdout.trim();
        console.log("Detected LaTeX:", latex);

        console.log("Generating Word file...");
        exec(`echo "${latex}" | pandoc -f latex -o result.docx`, (err2) => {
            if (err2) {
                console.error(err2);
                return;
            }

            console.log("Done! Check result.docx");
        });
    });
}

run();
```

---

# ▶ Run Project

Place your PDF file as:

```
sample.pdf
```

Then run:

```bash
node server/index.js
```

Output:

```
result.docx
```

Open in Microsoft Word.
Equation will be fully editable.

---

# ✅ Why This Works

Microsoft Word stores equations in:

OMML (Office Math Markup Language)

Pandoc converts:

LaTeX → OMML → DOCX

That is why equations are editable and native.

---

# ⚠ Limitations

- Only processes first page (can be extended)
- No layout detection yet
- No multi-equation separation
- No text + math reconstruction
- Accuracy depends on Pix2Tex model

---

# 🔥 Possible Improvements

- Multi-page support
- Detect multiple equation areas
- Merge text and math
- Add web upload UI
- Create Electron desktop app
- Deploy as SaaS

---

# 💡 Important Notes

This project is:

✔ 100% free  
✔ No paid API  
✔ Fully local  
✔ Produces real editable Word equations  

But:

⚠ Not pure JavaScript (requires Python for math OCR)

---

# 📌 Final Result Example

PDF contains:

∫ x² dx

Output Word file:

Editable equation:
∫ x² dx

You can click and modify it in Word.

---

# License

MIT



password 096Ihramadi.