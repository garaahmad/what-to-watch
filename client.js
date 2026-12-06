let timer;
document.addEventListener('click', async event => {
  const button = event.target.closest('button[data-copy]');
  if (!button) return;
  const toast = document.querySelector('#toast');
  try {
    await navigator.clipboard.writeText(button.dataset.copy);
    toast.textContent = button.textContent.includes('رابط') ? 'تم نسخ رابط نتفليكس' : 'تم نسخ الاسم';
  } catch {
    toast.textContent = 'تعذّر النسخ. تحقّق من إذن الحافظة.';
  }
  clearTimeout(timer);
  timer = setTimeout(() => toast.textContent = '', 3000);
});
