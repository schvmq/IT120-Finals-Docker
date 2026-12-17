(() => {
  const board = document.querySelector('.board');
  if (!board) return;

  const feedback = document.querySelector('#board-feedback');
  const notify = (message, error = false) => {
    feedback.textContent = message;
    feedback.className = error ? 'board-notice board-notice-error' : 'board-notice';
  };

  let dragged = null;
  for (const card of board.querySelectorAll('.task-card')) {
    card.addEventListener('dragstart', (event) => {
      if (event.target.closest('button, select, input, textarea, a') || card.dataset.canMove !== 'true') {
        event.preventDefault();
        if (card.dataset.canMove !== 'true') {
          notify("Only the assigned member can update this task's status.", true);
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

  for (const column of board.querySelectorAll('.board-column')) {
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
      if (current === column) return;
      try {
        const response = await fetch('/api/tasks/' + encodeURIComponent(dragged.dataset.taskId) + '/status', {
          method: 'POST', headers: {'Content-Type': 'application/json', 'Accept': 'application/json'},
          body: JSON.stringify({status: column.dataset.status})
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
})();
