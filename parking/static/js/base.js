/* ====== 公共 JS —— Ajax 封装 / Toast / Modal 工具 ====== */

// ===== Toast 通知 =====
window.showToast = function(msg, type = 'info') {
    type = ['success', 'warning', 'error', 'info'].includes(type) ? type : 'info';
    const iconMap = { success: 'bi-check-circle-fill', warning: 'bi-exclamation-triangle-fill',
                      error: 'bi-x-circle-fill', info: 'bi-info-circle-fill' };
    const clsMap = { success: 'text-bg-success', warning: 'text-bg-warning',
                     error: 'text-bg-danger', info: 'text-bg-primary' };

    let host = document.querySelector('.toast-container-fixed');
    if (!host) {
        host = document.createElement('div');
        host.className = 'toast-container-fixed';
        document.body.appendChild(host);
    }
    const toast = document.createElement('div');
    toast.className = `toast ${clsMap[type]} border-0`;
    toast.setAttribute('role', 'alert');
    toast.innerHTML = `
        <div class="toast-body d-flex align-items-center gap-2">
            <i class="bi ${iconMap[type]}"></i><span>${msg}</span>
            <button type="button" class="btn-close btn-close-white ms-auto" data-bs-dismiss="toast"></button>
        </div>`;
    host.appendChild(toast);
    const bsToast = bootstrap.Toast.getOrCreateInstance(toast, { delay: 2800 });
    bsToast.show();
};

// ===== 全局 Ajax（fetch 封装，带 CSRF token）=====
window.ajax = function(url, options = {}) {
    const opts = Object.assign({ method: 'GET', credentials: 'same-origin' }, options);
    opts.headers = Object.assign({
        'X-Requested-With': 'XMLHttpRequest',
        'X-CSRFToken': window.getCsrfToken ? window.getCsrfToken() : getCookie('csrftoken'),
    }, opts.headers || {});
    if (opts.body && typeof opts.body === 'object' && !(opts.body instanceof FormData)) {
        opts.headers['Content-Type'] = opts.headers['Content-Type'] || 'application/json';
        opts.body = JSON.stringify(opts.body);
    }
    return fetch(url, opts).then(r => r.json()).catch(e => ({ status: false, error: e.message }));
};

function getCookie(name) {
    const m = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'));
    return m ? decodeURIComponent(m[2]) : '';
}

window.getCsrfToken = function() { return getCookie('csrftoken'); };

// ===== 确认弹窗 =====
window.confirmDialog = function(title, message) {
    return new Promise(resolve => {
        const html = `
            <div class="modal fade" id="_confirmMod" tabindex="-1">
                <div class="modal-dialog modal-dialog-centered">
                    <div class="modal-content">
                        <div class="modal-header"><h5 class="modal-title">${title}</h5>
                            <button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>
                        <div class="modal-body">${message}</div>
                        <div class="modal-footer">
                            <button class="btn btn-secondary" data-bs-dismiss="modal">取消</button>
                            <button class="btn btn-danger" id="_confirmYes">确定</button>
                        </div>
                    </div>
                </div>
            </div>`;
        document.body.insertAdjacentHTML('beforeend', html);
        const modEl = document.getElementById('_confirmMod');
        const mod = new bootstrap.Modal(modEl);
        mod.show();
        document.getElementById('_confirmYes').onclick = () => { mod.hide(); resolve(true); };
        modEl.addEventListener('hidden.bs.modal', () => { modEl.remove(); resolve(false); }, { once: true });
    });
};

// ===== 表单错误渲染 =====
window.renderFormErrors = function(formEl, errors) {
    // 先清除旧错误
    formEl.querySelectorAll('.field-errors').forEach(el => el.remove());
    formEl.querySelectorAll('.is-invalid').forEach(el => el.classList.remove('is-invalid'));
    if (!errors) return;
    Object.keys(errors).forEach(field => {
        const input = formEl.querySelector(`[name="${field}"]`);
        if (input) {
            input.classList.add('is-invalid');
            const errDiv = document.createElement('div');
            errDiv.className = 'field-errors';
            errDiv.textContent = errors[field].join('；');
            input.parentNode.appendChild(errDiv);
        }
    });
};

// ===== URL 参数保留 =====
window.buildUrlWithParams = function(base, extra = {}) {
    const params = new URLSearchParams(window.location.search);
    Object.keys(extra).forEach(k => {
        if (extra[k] !== '' && extra[k] !== null && extra[k] !== undefined) {
            params.set(k, extra[k]);
        } else {
            params.delete(k);
        }
    });
    return base + (params.toString() ? '?' + params.toString() : '');
};

// ===== 分页 URL =====
window.pageUrl = function(page) {
    return window.buildUrlWithParams(window.location.pathname, { page });
};
