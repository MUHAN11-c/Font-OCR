/**
 * upload.js — 拖拽上传 + 文件选择
 * 触发上传后调用 `onFileSelected(file)` 回调
 */

let _onFileCallback = null;
let dropzone, fileInput;

/**
 * 初始化上传交互
 * @param {function(File): void} onFile - 用户选择/拖拽文件后的回调
 */
export function initUpload(onFile) {
  _onFileCallback = onFile;
  dropzone = document.getElementById('dropzone');
  fileInput = document.getElementById('fileInput');

  // 拖拽事件
  dropzone.addEventListener('dragover', e => {
    e.preventDefault();
    dropzone.classList.add('drag');
  });
  dropzone.addEventListener('dragleave', () => dropzone.classList.remove('drag'));
  dropzone.addEventListener('drop', e => {
    e.preventDefault();
    dropzone.classList.remove('drag');
    if (e.dataTransfer.files.length) {
      _onFileCallback(e.dataTransfer.files[0]);
    }
  });

  // 点击上传 / 文件选择
  dropzone.addEventListener('click', () => fileInput.click());
  fileInput.addEventListener('change', () => {
    if (fileInput.files.length) {
      _onFileCallback(fileInput.files[0]);
    }
  });
}
