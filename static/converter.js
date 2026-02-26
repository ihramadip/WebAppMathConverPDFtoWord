document.addEventListener('DOMContentLoaded', function() {
    const pdfFileInput = document.getElementById('pdf-file');
    const uploadContainer = document.getElementById('upload-container');
    const statusContainer = document.getElementById('status-container');
    const resultContainer = document.getElementById('result-container');
    const downloadLink = document.getElementById('download-link');
    const latexResult = document.getElementById('latex-result');
    const csrfToken = document.querySelector('meta[name="csrf-token"]').getAttribute('content');

    // Drag and drop events
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        uploadContainer.addEventListener(eventName, preventDefaults, false);
    });

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    ['dragenter', 'dragover'].forEach(eventName => {
        uploadContainer.addEventListener(eventName, () => uploadContainer.classList.add('bg-light'), false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        uploadContainer.addEventListener(eventName, () => uploadContainer.classList.remove('bg-light'), false);
    });

    uploadContainer.addEventListener('drop', handleDrop, false);

    function handleDrop(e) {
        const dt = e.dataTransfer;
        const files = dt.files;
        if (files.length > 0 && files[0].type === 'application/pdf') {
            uploadFile(files[0]);
        } else {
            alert('Silakan unggah file PDF.');
        }
    }

    pdfFileInput.addEventListener('change', function() {
        if (this.files.length > 0) {
            uploadFile(this.files[0]);
        }
    });

    async function uploadFile(file) {
        // Reset UI
        uploadContainer.classList.add('d-none');
        statusContainer.classList.remove('d-none');
        resultContainer.classList.add('d-none');

        const formData = new FormData();
        formData.append('file', file);

        try {
            const response = await fetch('/api/convert_math_pdf', {
                method: 'POST',
                headers: {
                    'X-CSRFToken': csrfToken
                },
                body: formData
            });

            const data = await response.json();

            if (data.success) {
                // Success UI
                statusContainer.classList.add('d-none');
                resultContainer.classList.remove('d-none');
                downloadLink.href = data.download_url;
                latexResult.innerText = data.latex;
            } else {
                // Error UI
                alert(data.error || 'Terjadi kesalahan saat konversi.');
                uploadContainer.classList.remove('d-none');
                statusContainer.classList.add('d-none');
            }
        } catch (error) {
            console.error('Error:', error);
            alert('Terjadi kesalahan koneksi atau server.');
            uploadContainer.classList.remove('d-none');
            statusContainer.classList.add('d-none');
        }
    }
});
