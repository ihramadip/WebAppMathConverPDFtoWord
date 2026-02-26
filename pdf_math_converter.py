import os
import io
import re
import fitz  # PyMuPDF
from pix2tex.cli import LatexOCR
import pypandoc
from PIL import Image, ImageEnhance, ImageOps

class PDFMathConverter:
    def __init__(self):
        print("Memuat model OCR Matematika (High Accuracy Mode)...")
        self.model = LatexOCR()

    def convert(self, pdf_path, output_docx_path):
        """Alur konversi dengan peningkatan akurasi tinggi."""
        try:
            doc = fitz.open(pdf_path)
            full_content = []
            
            print(f"Memproses {len(doc)} halaman dengan resolusi tinggi...")
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                print(f"Scanning halaman {page_num + 1}...")
                
                # Gunakan get_text("dict") untuk analisis layout yang lebih presisi
                blocks = page.get_text("blocks")
                blocks.sort(key=lambda b: (b[1], b[0]))
                
                for b in blocks:
                    # b = (x0, y0, x1, y1, "text", block_no, block_type)
                    text = b[4].strip()
                    block_type = b[6] # 0 = text, 1 = image/vector
                    
                    # Jika blok adalah gambar atau dicurigai sebagai matematika
                    if block_type == 1 or not text or self._is_likely_math(text):
                        # RENDERING RESOLUSI TINGGI (Scale 3.5 = Sangat Tajam)
                        pix = page.get_pixmap(clip=b[:4], matrix=fitz.Matrix(3.5, 3.5))
                        
                        # PRE-PROCESSING GAMBAR UNTUK OCR
                        img_bytes = pix.tobytes("png")
                        img = Image.open(io.BytesIO(img_bytes))
                        
                        # Tingkatkan kontras agar simbol matematika lebih tegas
                        enhancer = ImageEnhance.Contrast(img)
                        img = enhancer.enhance(1.8) 
                        img = ImageOps.grayscale(img) # Ubah ke grayscale untuk fokus bentuk
                        
                        try:
                            latex = self.model(img)
                            if latex and len(latex.strip()) > 1:
                                # PEMBERSIHAN LATEX (Post-Processing)
                                clean_latex = self._clean_latex(latex)
                                full_content.append(f"\n$${clean_latex}$$\n")
                        except Exception as e:
                            print(f"OCR Skip error: {e}")
                    else:
                        # Ini teks biasa, bersihkan karakter aneh yang sering muncul di PDF
                        clean_text = text.replace('\n', ' ').strip()
                        full_content.append(f"\n{clean_text}\n")

            if not full_content:
                raise Exception("Konten PDF tidak berhasil dikonversi.")

            # Gabungkan konten dengan pembersihan akhir
            final_markdown = "".join(full_content)
            
            # KONVERSI KE DOCX DENGAN PANDOC (Optimasi Argument)
            print("Finalizing Word document...")
            
            # Susun argumen secara dinamis untuk menghindari NoneType error
            extra_args = ['--wrap=none', '--standalone']
            if os.path.exists('custom_template.docx'):
                extra_args.append('--reference-doc=custom_template.docx')

            pypandoc.convert_text(
                final_markdown, 
                'docx', 
                format='markdown+tex_math_dollars+raw_tex',
                outputfile=output_docx_path,
                extra_args=extra_args
            )
            
            return {
                'success': True,
                'latex_preview': final_markdown[:500] + "...",
                'output_file': output_docx_path
            }
            
        except Exception as e:
            print(f"Error detail: {str(e)}")
            return {'success': False, 'message': f"Gagal konversi: {str(e)}"}
        finally:
            if 'doc' in locals(): doc.close()

    def _is_likely_math(self, text):
        """Heuristik deteksi matematika yang diperketat."""
        # Simbol-simbol yang hampir pasti adalah bagian dari rumus
        math_indicators = ['\\', '^', '_', '{', '}', '=', '+', '-', '*', '/', '∫', '∑', '√', '±', '≡']
        if not text: return True
        
        # Jika mengandung simbol indikator utama
        has_symbol = any(s in text for s in math_indicators)
        
        # Jika teksnya sangat pendek dan mengandung tanda baca matematika
        if len(text) < 10 and any(c in text for c in '=+-<>():'):
            return True
            
        # Jika rasio angka dibanding huruf cukup tinggi
        digits = sum(c.isdigit() for c in text)
        letters = sum(c.isalpha() for c in text)
        if letters > 0 and (digits / letters) > 0.5:
            return True

        return has_symbol

    def _clean_latex(self, latex):
        """Membersihkan output LaTeX agar rapi di Word."""
        # 1. Hapus \qquad atau \quad yang berlebihan (sering menyebabkan melar di Word)
        latex = re.sub(r'\\qquad\s*', ' ', latex)
        latex = re.sub(r'\\quad\s*', ' ', latex)
        
        # 2. Perbaiki spasi berlebih
        latex = re.sub(r'\s{2,}', ' ', latex)
        
        # 3. Hapus \text{...} yang membungkus seluruh rumus (sering salah deteksi dari OCR)
        # tapi tetap simpan isinya
        match = re.match(r'^\\text\{(.+)\}$', latex.strip())
        if match:
            latex = match.group(1)
            
        # 4. Standarisasi karakter matematika umum
        latex = latex.replace('·', '\cdot')
        
        return latex.strip()

converter = PDFMathConverter()
