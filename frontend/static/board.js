(() => {
  const board = document.querySelector('.board');
  // Inline creation works in both Kanban and List views.
  const root = document;

  const feedback = document.querySelector('#board-feedback');
  const notify = (message, error = false) => {
    feedback.textContent = message;
    feedback.className = error ? 'board-notice board-notice-error' : 'board-notice';
  };

  let dragged = null;
  for (const card of (board ? board.querySelectorAll('.task-card') : [])) {
    card.addEventListener('dragstart', (event) => {
      if (event.target.closest('button, select, input, textarea, a') || card.dataset.canMove !== 'true') {
        event.preventDefault();
        if (card.dataset.canMove !== 'true') {
          notify('Only the assigned member can update this task\'s status.', true);
        }
        return;
      }
      dragged = card;
      event.dataTransfer.effectAllowed = 'move';
      event.dataTransfer.setData('text/plain', card.dataset.taskId);
      card.classList.add('is-dragging');
    });
    card.addEventListener('dragend', () => {
      card.classList.remove('is-dragging');
      board.querySelectorAll('.board-column').forEach(column => column.classList.remove('drag-over'));
      dragged = null;
    });
  }

  for (const column of (board ? board.querySelectorAll('.board-column') : [])) {
    column.addEventListener('dragover', (event) => {
      if (!dragged) return;
      event.preventDefault();
      event.dataTransfer.dropEffect = 'move';
      column.classList.add('drag-over');
    });
    column.addEventListener('dragleave', (event) => {
      if (!column.contains(event.relatedTarget)) column.classList.remove('drag-over');
    });
    column.addEventListener('drop', async (event) => {
      event.preventDefault();
      column.classList.remove('drag-over');
      if (!dragged) return;
      const current = dragged.closest('.board-column');
      const nextStatus = column.dataset.status;
      if (current === column) return;
      try {
        const response = await fetch('/api/tasks/' + encodeURIComponent(dragged.dataset.taskId) + '/status', {
          method: 'POST', headers: {'Content-Type': 'application/json', 'Accept': 'application/json'},
          body: JSON.stringify({status: nextStatus})
        });
        if (!response.ok) {
          const data = await response.json().catch(() => ({}));
          throw new Error(data.error || 'Unable to save status.');
        }
        window.location.reload();
      } catch (error) {
        notify(error.message || 'Status update failed. Please try again.', true);
      }
    });
  }

  const showForm = (name) => {
    const form = root.querySelector('[data-inline-form="' + name + '"]');
    if (!form) return;
    form.hidden = false;
    root.querySelectorAll('[data-open-form="' + name + '"]').forEach(button => button.hidden = true);
    form.querySelector('[name="title"]').focus();
  };

  document.querySelectorAll('[data-focus-quick]').forEach(button => button.addEventListener('click', () => {
    showForm(button.dataset.focusQuick);
  }));

  root.querySelectorAll('[data-open-form]').forEach(button => button.addEventListener('click', () => showForm(button.dataset.openForm)));

  root.querySelectorAll('[data-inline-form]').forEach(form => {
    const group = form.dataset.inlineForm;
    const buttons = () => root.querySelectorAll('[data-open-form="' + group + '"]');
    const submit = form.querySelector('[type="submit"]');
    form.querySelector('[data-cancel-form]').addEventListener('click', () => {
      form.reset();
      form.hidden = true;
      buttons().forEach(button => button.hidden = false);
      form.querySelector('.quick-error').textContent = '';
    });
    form.addEventListener('submit', async event => {
      event.preventDefault();
      const error = form.querySelector('.quick-error');
      error.textContent = '';
      submit.disabled = true;
      try {
        const response = await fetch(form.action, {
          method: 'POST', headers: {'Accept': 'application/json'}, body: new FormData(form)
        });
        if (!response.ok) throw new Error('Unable to create task. Check the required fields.');
        window.location.reload();
      } catch (e) {
        error.textContent = e.message;
        submit.disabled = false;
      }
    });
  });
})();