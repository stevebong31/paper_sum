document.addEventListener('DOMContentLoaded', () => {
    // === Elements ===
    const tabBtns = document.querySelectorAll('.tab-btn');
    const tabUrl = document.getElementById('tab-url');
    const tabFile = document.getElementById('tab-file');
    const urlInput = document.getElementById('url-input');
    const fileInput = document.getElementById('file-input');
    const fileName = document.getElementById('file-name');
    const dropzone = document.getElementById('dropzone');
    const submitBtn = document.getElementById('submit-btn');
    const progressBar = document.getElementById('progress-bar');
    const progressFill = document.getElementById('progress-fill');
    const progressText = document.getElementById('progress-text');
    const errorMsg = document.getElementById('error-msg');
    const results = document.getElementById('results');
    const summaryContent = document.getElementById('summary-content');
    const translationContent = document.getElementById('translation-content');
    const resultTabBtns = document.querySelectorAll('.result-tab-btn');
    const resultTabContents = document.querySelectorAll('.result-tab-content');
    const apiKeyInput = document.getElementById('api-key-input');
    const modelSelect = document.getElementById('model-select');

    let currentMode = 'url';

    // === Input Tabs ===
    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            tabBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            currentMode = btn.dataset.tab;
            tabUrl.style.display = currentMode === 'url' ? 'block' : 'none';
            tabFile.style.display = currentMode === 'file' ? 'block' : 'none';
        });
    });

    // === Result Tabs ===
    resultTabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            resultTabBtns.forEach(b => b.classList.remove('active'));
            resultTabContents.forEach(c => c.classList.remove('active'));
            btn.classList.add('active');
            document.getElementById(btn.dataset.target).classList.add('active');
        });
    });

    // === Dropzone ===
    dropzone.addEventListener('dragover', e => {
        e.preventDefault();
        dropzone.classList.add('dragover');
    });
    dropzone.addEventListener('dragleave', () => {
        dropzone.classList.remove('dragover');
    });
    dropzone.addEventListener('drop', e => {
        e.preventDefault();
        dropzone.classList.remove('dragover');
        if (e.dataTransfer.files.length) {
            fileInput.files = e.dataTransfer.files;
            showFileName(e.dataTransfer.files[0]);
        }
    });
    fileInput.addEventListener('change', () => {
        if (fileInput.files.length) showFileName(fileInput.files[0]);
    });

    function showFileName(file) {
        fileName.textContent = `${file.name} (${(file.size / 1024 / 1024).toFixed(2)} MB)`;
    }

    // === Submit ===
    submitBtn.addEventListener('click', async () => {
        hideError();
        results.classList.remove('show');

        const apiKey = apiKeyInput.value.trim();
        const model = modelSelect.value;

        const formData = new FormData();
        if (apiKey) formData.append('api_key', apiKey);
        formData.append('model', model);

        if (currentMode === 'url') {
            const url = urlInput.value.trim();
            if (!url) return showError('URL을 입력해주세요.');
            formData.append('url', url);
        } else {
            if (!fileInput.files.length) return showError('PDF 파일을 선택해주세요.');
            formData.append('file', fileInput.files[0]);
        }

        showProgress();
        submitBtn.disabled = true;

        try {
            // Simulate progress
            let progress = 0;
            const progressInterval = setInterval(() => {
                progress = Math.min(progress + Math.random() * 8, 90);
                updateProgress(progress, getProgressMessage(progress));
            }, 800);

            const response = await fetch('/api/process', {
                method: 'POST',
                body: formData
            });

            clearInterval(progressInterval);

            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || '처리 중 오류가 발생했습니다.');
            }

            updateProgress(100, '완료!');
            const data = await response.json();

            setTimeout(() => {
                hideProgress();
                renderResults(data);
            }, 500);

        } catch (err) {
            hideProgress();
            showError(err.message);
        } finally {
            submitBtn.disabled = false;
        }
    });

    function getProgressMessage(progress) {
        if (progress < 20) return 'PDF를 분석하는 중...';
        if (progress < 40) return '텍스트를 추출하는 중...';
        if (progress < 60) return '논문을 요약하는 중...';
        if (progress < 80) return '문단별 번역 중...';
        return '결과를 정리하는 중...';
    }

    // === Progress ===
    function showProgress() {
        progressBar.classList.add('show');
        updateProgress(5, 'PDF를 분석하는 중...');
    }
    function hideProgress() {
        progressBar.classList.remove('show');
        progressFill.style.width = '0%';
    }
    function updateProgress(pct, msg) {
        progressFill.style.width = pct + '%';
        progressText.textContent = msg;
    }

    // === Error ===
    function showError(msg) {
        errorMsg.textContent = msg;
        errorMsg.classList.add('show');
    }
    function hideError() {
        errorMsg.classList.remove('show');
    }

    // === Render Results ===
    function renderResults(data) {
        // Summary - parse markdown simply
        summaryContent.innerHTML = simpleMarkdown(data.summary);

        // Translation sections
        translationContent.innerHTML = '';
        data.sections.forEach((section, idx) => {
            const block = document.createElement('div');
            block.className = 'section-block';

            const sectionTitle = section.translated_title
                ? `${section.translated_title} <span style="font-weight:400;font-size:.85rem;color:#888;margin-left:.5rem;">(${section.title})</span>`
                : section.title;

            let paragraphsHTML = '';
            section.paragraphs.forEach((para, pIdx) => {
                const paraId = `para-${idx}-${pIdx}`;
                paragraphsHTML += `
                    <div class="paragraph-block">
                        <div class="translated-text">${escapeHtml(para.translated)}</div>
                        <button class="citation-btn" data-target="${paraId}" onclick="toggleCitation(this, '${paraId}')">
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20"/></svg>
                            원문 보기
                        </button>
                        <div class="original-text" id="${paraId}">
                            <div class="original-text-inner">${escapeHtml(para.original)}</div>
                        </div>
                    </div>
                `;
            });

            block.innerHTML = `
                <div class="section-header" onclick="toggleSection(this)">
                    <h3>${sectionTitle}</h3>
                    <span class="toggle-icon">▼</span>
                </div>
                <div class="section-body">
                    ${paragraphsHTML}
                </div>
            `;

            translationContent.appendChild(block);
        });

        results.classList.add('show');
        results.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }

    // === Helpers ===
    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    function simpleMarkdown(text) {
        if (!text) return '';
        let html = escapeHtml(text);
        // Headers
        html = html.replace(/^### (.+)$/gm, '<h3>$1</h3>');
        html = html.replace(/^## (.+)$/gm, '<h2>$1</h2>');
        html = html.replace(/^# (.+)$/gm, '<h1>$1</h1>');
        // Bold
        html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
        // Lists
        html = html.replace(/^- (.+)$/gm, '<li>$1</li>');
        html = html.replace(/^(\d+)\. (.+)$/gm, '<li>$2</li>');
        html = html.replace(/(<li>.*<\/li>\n?)+/g, (match) => `<ul>${match}</ul>`);
        // Line breaks
        html = html.replace(/\n\n/g, '<br><br>');
        html = html.replace(/\n/g, '<br>');
        return html;
    }
});

// === Global togglers (called from inline onclick) ===
function toggleSection(header) {
    header.classList.toggle('open');
    const body = header.nextElementSibling;
    body.classList.toggle('open');
}

function toggleCitation(btn, targetId) {
    btn.classList.toggle('open');
    const el = document.getElementById(targetId);
    el.classList.toggle('open');
    btn.innerHTML = el.classList.contains('open')
        ? `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20"/></svg> 원문 닫기`
        : `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20"/></svg> 원문 보기`;
}
