(() => {
  const showForm = (name) => {
    const form = document.querySelector('[data-inline-form="' + name + '"]');
    if (!form) return;
    form.hidden = false;
    document.querySelectorAll('[data-open-form="' + name + '"]').forEach(button => button.hidden = true);
    form.querySelector('[name="title"]').focus();
  };

  document.querySelectorAll('[data-focus-quick]').forEach(button => {
    button.addEventListener('click', () => showForm(button.dataset.focusQuick));
  });

  document.querySelectorAll('[data-open-form]').forEach(button => {
    button.addEventListener('click', () => showForm(button.dataset.openForm));
  });

  document.querySelectorAll('[data-inline-form]').forEach(form => {
    const group = form.dataset.inlineForm;
    const buttons = () => document.querySelectorAll('[data-open-form="' + group + '"]');
    const submit = form.querySelector('[type="submit"]');
    form.querySelector('[data-cancel-form]').addEventListener('click', () => {
      form.reset();
      form.hidden = true;
      buttons().forEach(button => button.hidden = false);
      form.querySelector('.quick-error').textContent = '';
    });
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const error = form.querySelector('.quick-error');
      error.textContent = '';
      submit.disabled = true;
      try {
        const response = await fetch(form.action, {
          method: 'POST', headers: {'Accept': 'application/json'}, body: new FormData(form)
        });
        if (!response.ok) {
          const data = await response.json().catch(() => ({}));
          throw new Error(data.error || 'Unable to create task. Check the required fields.');
        }
        window.location.reload();
      } catch (e) {
        error.textContent = e.message;
        submit.disabled = false;
      }
    });
  });
})();
