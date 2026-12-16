(() => {
  // Team selection always drives the available assignees; never show members
  // belonging only to another team. Backend repeats the same membership check.
  document.querySelectorAll('form').forEach(form => {
    const team = form.querySelector('[data-team-picker]');
    const assignee = form.querySelector('[data-assignee-picker]');
    if (!team || !assignee) return;
    let sequence = 0;
    const reloadMembers = async () => {
      const serial = ++sequence;
      const previous = assignee.value;
      assignee.disabled = true;
      assignee.replaceChildren(new Option('Loading members…', ''));
      try {
        const response = await fetch('/api/teams/' + encodeURIComponent(team.value) + '/members', {
          headers: {'Accept': 'application/json'}
        });
        if (!response.ok) throw new Error('Unable to load team members');
        const data = await response.json();
        if (serial !== sequence) return;
        assignee.replaceChildren(new Option('Unassigned', ''));
        data.members.forEach(member => assignee.add(new Option(member.name, member.id)));
        if (data.members.some(member => String(member.id) === previous)) assignee.value = previous;
        assignee.disabled = false;
      } catch (error) {
        if (serial !== sequence) return;
        assignee.replaceChildren(new Option('Unable to load members', ''));
        assignee.disabled = true;
      }
    };
    team.addEventListener('change', reloadMembers);
    reloadMembers();
  });
})();