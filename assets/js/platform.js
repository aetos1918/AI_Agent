/* ================================================================
   AI Engineering Masterclass — Platform JavaScript
   Offline-capable, no external CDN dependencies
   ================================================================ */

'use strict';

// ── GLOBAL STATE ──────────────────────────────────────────────────
const AIEMasterclass = {
  version: '1.0.0',
  currentChapter: null,
  settings: {
    theme: 'dark',
    fontSize: 15,
    sidebarOpen: true
  },
  progress: {},
  bookmarks: [],
  notes: {},
  searchIndex: []
};

// ── INITIALIZATION ─────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  loadSettings();
  loadProgress();
  loadBookmarks();
  loadNotes();
  initTheme();
  initFontSize();
  initCopyButtons();
  initHints();
  initSolutions();
  initQuizzes();
  initFlashcards();
  initChecklists();
  initNotesPanels();
  initBookmarkButtons();
  initSearch();
  initActiveNav();
  initMobileMenu();
  buildSearchIndex();
  updateProgressDisplay();
  markChapterVisited();
});

// ── SETTINGS PERSISTENCE ───────────────────────────────────────────
function loadSettings() {
  try {
    const saved = localStorage.getItem('aiem_settings');
    if (saved) Object.assign(AIEMasterclass.settings, JSON.parse(saved));
  } catch(e) {}
}

function saveSettings() {
  try {
    localStorage.setItem('aiem_settings', JSON.stringify(AIEMasterclass.settings));
  } catch(e) {}
}

// ── THEME ──────────────────────────────────────────────────────────
function initTheme() {
  applyTheme(AIEMasterclass.settings.theme);
  const btn = document.getElementById('theme-toggle');
  if (btn) {
    btn.addEventListener('click', toggleTheme);
    updateThemeBtn();
  }
}

function applyTheme(theme) {
  document.documentElement.setAttribute('data-theme', theme);
  AIEMasterclass.settings.theme = theme;
  saveSettings();
}

function toggleTheme() {
  const newTheme = AIEMasterclass.settings.theme === 'dark' ? 'light' : 'dark';
  applyTheme(newTheme);
  updateThemeBtn();
}

function updateThemeBtn() {
  const btn = document.getElementById('theme-toggle');
  if (!btn) return;
  const isDark = AIEMasterclass.settings.theme === 'dark';
  btn.innerHTML = isDark ? '☀️ Light Mode' : '🌙 Dark Mode';
}

// ── FONT SIZE ──────────────────────────────────────────────────────
function initFontSize() {
  applyFontSize(AIEMasterclass.settings.fontSize);
  const incBtn = document.getElementById('font-increase');
  const decBtn = document.getElementById('font-decrease');
  const display = document.getElementById('font-size-display');
  if (incBtn) incBtn.addEventListener('click', () => changeFontSize(1));
  if (decBtn) decBtn.addEventListener('click', () => changeFontSize(-1));
}

function applyFontSize(size) {
  size = Math.max(12, Math.min(22, size));
  document.documentElement.style.fontSize = size + 'px';
  AIEMasterclass.settings.fontSize = size;
  const display = document.getElementById('font-size-display');
  if (display) display.textContent = size + 'px';
  saveSettings();
}

function changeFontSize(delta) {
  applyFontSize(AIEMasterclass.settings.fontSize + delta);
}

// ── COPY CODE BUTTONS ──────────────────────────────────────────────
function initCopyButtons() {
  // Add copy buttons to all pre blocks that don't have them
  document.querySelectorAll('pre').forEach(pre => {
    if (pre.querySelector('.copy-btn')) return;
    if (!pre.querySelector('.pre-header')) {
      const code = pre.querySelector('code');
      const lang = code ? (code.className.match(/language-(\w+)/) || ['','text'])[1] : 'text';
      const header = document.createElement('div');
      header.className = 'pre-header';
      header.innerHTML = `<span class="pre-lang">${lang}</span><button class="copy-btn">Copy</button>`;
      pre.insertBefore(header, pre.firstChild);
    }
  });

  document.addEventListener('click', e => {
    if (e.target.classList.contains('copy-btn')) {
      const pre = e.target.closest('pre');
      const code = pre ? pre.querySelector('code') : null;
      if (!code) return;
      navigator.clipboard.writeText(code.innerText).then(() => {
        e.target.textContent = '✓ Copied!';
        e.target.classList.add('copied');
        setTimeout(() => {
          e.target.textContent = 'Copy';
          e.target.classList.remove('copied');
        }, 2000);
      }).catch(() => {
        // Fallback
        const sel = window.getSelection();
        const range = document.createRange();
        range.selectNodeContents(code);
        sel.removeAllRanges();
        sel.addRange(range);
        document.execCommand('copy');
        sel.removeAllRanges();
        e.target.textContent = '✓ Copied!';
        setTimeout(() => { e.target.textContent = 'Copy'; }, 2000);
      });
    }
  });
}

// ── HINTS (EXPANDABLE) ─────────────────────────────────────────────
function initHints() {
  document.querySelectorAll('.hint-toggle').forEach(toggle => {
    toggle.addEventListener('click', () => {
      const container = toggle.closest('.hint-container');
      const content = container.querySelector('.hint-content');
      toggle.classList.toggle('open');
      content.classList.toggle('open');
    });
  });
}

// ── SOLUTIONS (EXPANDABLE) ─────────────────────────────────────────
function initSolutions() {
  document.querySelectorAll('.solution-toggle').forEach(toggle => {
    toggle.addEventListener('click', () => {
      const container = toggle.closest('.solution-container');
      const content = container.querySelector('.solution-content');
      toggle.classList.toggle('open');
      content.classList.toggle('open');
    });
  });
}

// ── QUIZZES ────────────────────────────────────────────────────────
function initQuizzes() {
  document.querySelectorAll('.quiz-container').forEach(quiz => {
    const submitBtn = quiz.querySelector('.quiz-submit');
    if (submitBtn) {
      submitBtn.addEventListener('click', () => gradeQuiz(quiz));
    }
    // Allow clicking on option divs to select radio
    quiz.querySelectorAll('.quiz-option').forEach(opt => {
      opt.addEventListener('click', () => {
        const radio = opt.querySelector('input[type="radio"]');
        if (radio) radio.checked = true;
      });
    });
  });
}

function gradeQuiz(quiz) {
  const questions = quiz.querySelectorAll('.quiz-question');
  let correct = 0;
  let total = questions.length;

  questions.forEach(question => {
    const selected = question.querySelector('input[type="radio"]:checked');
    const feedback = question.querySelector('.quiz-feedback');
    const options = question.querySelectorAll('.quiz-option');

    // Reset
    options.forEach(o => o.classList.remove('correct', 'incorrect'));
    if (feedback) {
      feedback.classList.remove('show', 'correct-fb', 'incorrect-fb');
    }

    if (!selected) return;

    const isCorrect = selected.closest('.quiz-option').dataset.correct === 'true';

    // Mark correct answer
    options.forEach(o => {
      if (o.dataset.correct === 'true') o.classList.add('correct');
    });

    if (isCorrect) {
      correct++;
      if (feedback) {
        feedback.classList.add('show', 'correct-fb');
      }
    } else {
      selected.closest('.quiz-option').classList.add('incorrect');
      if (feedback) {
        feedback.classList.add('show', 'incorrect-fb');
      }
    }
  });

  // Show score
  const scoreEl = quiz.querySelector('.quiz-score');
  if (scoreEl) {
    const pct = Math.round((correct / total) * 100);
    scoreEl.textContent = `Score: ${correct}/${total} (${pct}%)`;
    scoreEl.style.color = pct >= 70 ? 'var(--accent2)' : pct >= 50 ? 'var(--accent5)' : 'var(--red)';
  }

  // Save quiz result
  const quizId = quiz.id || quiz.dataset.quizId;
  if (quizId) {
    if (!AIEMasterclass.progress.quizzes) AIEMasterclass.progress.quizzes = {};
    AIEMasterclass.progress.quizzes[quizId] = { correct, total, pct: Math.round((correct/total)*100) };
    saveProgress();
  }
}

// ── FLASHCARDS ─────────────────────────────────────────────────────
function initFlashcards() {
  document.querySelectorAll('.flashcard-deck').forEach(deck => {
    const cards = deck.querySelectorAll('.flashcard');
    const counter = deck.querySelector('.fc-counter');
    const prevBtn = deck.querySelector('[data-fc-prev]');
    const nextBtn = deck.querySelector('[data-fc-next]');
    let current = 0;

    if (!cards.length) return;

    function showCard(idx) {
      cards.forEach((c, i) => {
        c.style.display = i === idx ? 'flex' : 'none';
        c.classList.remove('flipped');
      });
      if (counter) counter.textContent = `${idx + 1} / ${cards.length}`;
    }

    cards.forEach(card => {
      card.addEventListener('click', () => card.classList.toggle('flipped'));
    });

    if (prevBtn) prevBtn.addEventListener('click', () => {
      current = (current - 1 + cards.length) % cards.length;
      showCard(current);
    });

    if (nextBtn) nextBtn.addEventListener('click', () => {
      current = (current + 1) % cards.length;
      showCard(current);
    });

    showCard(0);
  });
}

// ── CHECKLISTS ─────────────────────────────────────────────────────
function initChecklists() {
  document.querySelectorAll('.checklist').forEach(list => {
    const listId = list.id || list.dataset.listId;
    
    // Load saved state
    if (listId) {
      const saved = getChecklistState(listId);
      list.querySelectorAll('input[type="checkbox"]').forEach((cb, i) => {
        if (saved[i]) {
          cb.checked = true;
          cb.closest('li').classList.add('checked');
        }
      });
    }

    list.addEventListener('change', e => {
      if (e.target.type === 'checkbox') {
        const li = e.target.closest('li');
        li.classList.toggle('checked', e.target.checked);
        if (listId) saveChecklistState(listId, list);
        updateProgressDisplay();
      }
    });
  });
}

function getChecklistState(listId) {
  try {
    const key = `aiem_cl_${listId}`;
    return JSON.parse(localStorage.getItem(key) || '{}');
  } catch(e) { return {}; }
}

function saveChecklistState(listId, list) {
  try {
    const state = {};
    list.querySelectorAll('input[type="checkbox"]').forEach((cb, i) => {
      state[i] = cb.checked;
    });
    localStorage.setItem(`aiem_cl_${listId}`, JSON.stringify(state));
  } catch(e) {}
}

// ── NOTES ──────────────────────────────────────────────────────────
function loadNotes() {
  try {
    const saved = localStorage.getItem('aiem_notes');
    if (saved) AIEMasterclass.notes = JSON.parse(saved);
  } catch(e) {}
}

function saveAllNotes() {
  try {
    localStorage.setItem('aiem_notes', JSON.stringify(AIEMasterclass.notes));
  } catch(e) {}
}

function initNotesPanels() {
  document.querySelectorAll('.notes-panel').forEach(panel => {
    const noteId = panel.dataset.noteId || window.location.pathname;
    const textarea = panel.querySelector('.notes-textarea');
    const saveBtn = panel.querySelector('.notes-save');

    if (textarea && AIEMasterclass.notes[noteId]) {
      textarea.value = AIEMasterclass.notes[noteId];
    }

    if (saveBtn) {
      saveBtn.addEventListener('click', () => {
        if (textarea) {
          AIEMasterclass.notes[noteId] = textarea.value;
          saveAllNotes();
          saveBtn.textContent = '✓ Saved!';
          setTimeout(() => { saveBtn.textContent = 'Save Notes'; }, 2000);
        }
      });
    }

    // Auto-save on input (debounced)
    if (textarea) {
      let debounceTimer;
      textarea.addEventListener('input', () => {
        clearTimeout(debounceTimer);
        debounceTimer = setTimeout(() => {
          AIEMasterclass.notes[noteId] = textarea.value;
          saveAllNotes();
        }, 1000);
      });
    }
  });
}

// ── BOOKMARKS ──────────────────────────────────────────────────────
function loadBookmarks() {
  try {
    const saved = localStorage.getItem('aiem_bookmarks');
    if (saved) AIEMasterclass.bookmarks = JSON.parse(saved);
  } catch(e) {}
}

function saveBookmarks() {
  try {
    localStorage.setItem('aiem_bookmarks', JSON.stringify(AIEMasterclass.bookmarks));
  } catch(e) {}
}

function initBookmarkButtons() {
  document.querySelectorAll('.bookmark-btn').forEach(btn => {
    const pageId = btn.dataset.pageId || window.location.pathname;
    const pageTitle = btn.dataset.pageTitle || document.title;

    // Check if already bookmarked
    if (AIEMasterclass.bookmarks.find(b => b.id === pageId)) {
      btn.classList.add('bookmarked');
      btn.innerHTML = '🔖 Bookmarked';
    }

    btn.addEventListener('click', () => {
      const idx = AIEMasterclass.bookmarks.findIndex(b => b.id === pageId);
      if (idx > -1) {
        AIEMasterclass.bookmarks.splice(idx, 1);
        btn.classList.remove('bookmarked');
        btn.innerHTML = '🔖 Bookmark';
      } else {
        AIEMasterclass.bookmarks.push({
          id: pageId,
          title: pageTitle,
          url: window.location.href,
          date: new Date().toISOString()
        });
        btn.classList.add('bookmarked');
        btn.innerHTML = '🔖 Bookmarked';
      }
      saveBookmarks();
      renderBookmarkPanel();
    });
  });
}

function renderBookmarkPanel() {
  const panel = document.getElementById('bookmark-list');
  if (!panel) return;
  if (!AIEMasterclass.bookmarks.length) {
    panel.innerHTML = '<p class="text-muted text-small" style="padding:10px 0">No bookmarks yet. Click 🔖 on any page to bookmark it.</p>';
    return;
  }
  panel.innerHTML = AIEMasterclass.bookmarks.map(b => `
    <a href="${b.url}" class="search-result-item">
      <div class="sr-title">${b.title}</div>
      <div class="sr-path">${new Date(b.date).toLocaleDateString()}</div>
    </a>
  `).join('');
}

// ── PROGRESS ───────────────────────────────────────────────────────
function loadProgress() {
  try {
    const saved = localStorage.getItem('aiem_progress');
    if (saved) AIEMasterclass.progress = JSON.parse(saved);
  } catch(e) {}
}

function saveProgress() {
  try {
    localStorage.setItem('aiem_progress', JSON.stringify(AIEMasterclass.progress));
  } catch(e) {}
}

function markChapterVisited() {
  const chapterId = document.body.dataset.chapterId;
  if (!chapterId) return;
  if (!AIEMasterclass.progress.visited) AIEMasterclass.progress.visited = {};
  if (!AIEMasterclass.progress.visited[chapterId]) {
    AIEMasterclass.progress.visited[chapterId] = {
      firstVisit: new Date().toISOString(),
      lastVisit: new Date().toISOString()
    };
  } else {
    AIEMasterclass.progress.visited[chapterId].lastVisit = new Date().toISOString();
  }
  saveProgress();
  updateProgressDisplay();
}

function markChapterComplete(chapterId) {
  if (!AIEMasterclass.progress.completed) AIEMasterclass.progress.completed = {};
  AIEMasterclass.progress.completed[chapterId] = new Date().toISOString();
  saveProgress();
  updateProgressDisplay();
  updateNavProgress();
}

function updateProgressDisplay() {
  // Update overall progress bar
  const progressBar = document.getElementById('overall-progress-bar');
  const progressText = document.getElementById('overall-progress-text');
  
  if (!progressBar && !progressText) return;

  const totalChapters = getTotalChapters();
  const completed = Object.keys(AIEMasterclass.progress.completed || {}).length;
  const pct = totalChapters > 0 ? Math.round((completed / totalChapters) * 100) : 0;

  if (progressBar) progressBar.style.width = pct + '%';
  if (progressText) progressText.textContent = `${completed}/${totalChapters} chapters (${pct}%)`;
}

function getTotalChapters() {
  // Count from navigation links
  return document.querySelectorAll('.nav-link[data-chapter-id]').length || 50;
}

function updateNavProgress() {
  document.querySelectorAll('.nav-link[data-chapter-id]').forEach(link => {
    const id = link.dataset.chapterId;
    const badge = link.querySelector('.nav-progress');
    if (!badge) return;
    if (AIEMasterclass.progress.completed && AIEMasterclass.progress.completed[id]) {
      badge.textContent = '✓';
      badge.className = 'nav-progress np-done';
    } else if (AIEMasterclass.progress.visited && AIEMasterclass.progress.visited[id]) {
      badge.textContent = '•';
      badge.className = 'nav-progress np-prog';
    }
  });
}

// Mark complete button
document.addEventListener('click', e => {
  if (e.target.id === 'mark-complete-btn' || e.target.dataset.action === 'mark-complete') {
    const chapterId = e.target.dataset.chapterId || document.body.dataset.chapterId;
    if (chapterId) {
      markChapterComplete(chapterId);
      e.target.textContent = '✓ Completed!';
      e.target.style.background = 'var(--accent2)';
    }
  }
});

// ── SEARCH ─────────────────────────────────────────────────────────
function buildSearchIndex() {
  // Build index from current page content
  const sections = document.querySelectorAll('h2, h3, .section-header h2, .section-header h3');
  sections.forEach(el => {
    const text = el.textContent.trim();
    const id = el.id || el.closest('[id]')?.id;
    AIEMasterclass.searchIndex.push({
      title: text,
      type: el.tagName.toLowerCase(),
      id: id,
      page: document.title,
      url: id ? `#${id}` : window.location.href
    });
  });
}

function initSearch() {
  const searchInput = document.getElementById('search-input');
  const searchModal = document.getElementById('search-modal');
  const modalInput = document.querySelector('.search-panel-input');
  const closeSearch = document.getElementById('close-search');

  if (searchInput) {
    searchInput.addEventListener('focus', openSearchModal);
    searchInput.addEventListener('input', e => {
      if (modalInput) modalInput.value = e.target.value;
      performSearch(e.target.value);
    });
  }

  if (modalInput) {
    modalInput.addEventListener('input', e => performSearch(e.target.value));
    modalInput.addEventListener('keydown', e => {
      if (e.key === 'Escape') closeSearchModal();
    });
  }

  if (closeSearch) closeSearch.addEventListener('click', closeSearchModal);

  if (searchModal) {
    searchModal.addEventListener('click', e => {
      if (e.target === searchModal) closeSearchModal();
    });
  }

  // Keyboard shortcut: Ctrl+K or /
  document.addEventListener('keydown', e => {
    if ((e.ctrlKey || e.metaKey) && e.key === 'k') {
      e.preventDefault();
      openSearchModal();
    }
  });
}

function openSearchModal() {
  const modal = document.getElementById('search-modal');
  if (modal) {
    modal.classList.add('open');
    const input = modal.querySelector('.search-panel-input');
    if (input) setTimeout(() => input.focus(), 50);
  }
}

function closeSearchModal() {
  const modal = document.getElementById('search-modal');
  if (modal) modal.classList.remove('open');
}

function performSearch(query) {
  const results = document.getElementById('search-results');
  if (!results) return;
  
  if (!query || query.length < 2) {
    results.innerHTML = '<p class="text-muted text-small" style="padding:12px">Type to search across all chapters...</p>';
    return;
  }

  const q = query.toLowerCase();
  const matches = AIEMasterclass.searchIndex.filter(item =>
    item.title.toLowerCase().includes(q)
  ).slice(0, 12);

  if (!matches.length) {
    results.innerHTML = '<p class="text-muted text-small" style="padding:12px">No results found.</p>';
    return;
  }

  results.innerHTML = matches.map(m => {
    const highlighted = m.title.replace(new RegExp(query, 'gi'), match => `<em>${match}</em>`);
    return `
      <a href="${m.url}" class="search-result-item" onclick="closeSearchModal()">
        <div class="sr-title">${highlighted}</div>
        <div class="sr-path">${m.page} › ${m.type.toUpperCase()}</div>
      </a>
    `;
  }).join('');
}

// ── ACTIVE NAV ─────────────────────────────────────────────────────
function initActiveNav() {
  const path = window.location.pathname;
  const href = window.location.href;
  document.querySelectorAll('.nav-link').forEach(link => {
    if (link.href === href || link.href.includes(path.split('/').pop())) {
      link.classList.add('active');
    }
  });
  updateNavProgress();
}

// ── MOBILE MENU ────────────────────────────────────────────────────
function initMobileMenu() {
  const toggle = document.getElementById('mobile-menu-toggle');
  const sidebar = document.getElementById('sidebar');
  if (toggle && sidebar) {
    toggle.addEventListener('click', () => sidebar.classList.toggle('open'));
    document.addEventListener('click', e => {
      if (!sidebar.contains(e.target) && !toggle.contains(e.target)) {
        sidebar.classList.remove('open');
      }
    });
  }
}

// ── SETTINGS PANEL ─────────────────────────────────────────────────
function toggleSettings() {
  const panel = document.getElementById('settings-panel');
  const progressPanel = document.getElementById('progress-panel');
  if (progressPanel) progressPanel.classList.remove('open');
  if (panel) panel.classList.toggle('open');
}

function toggleProgress() {
  const panel = document.getElementById('progress-panel');
  const settingsPanel = document.getElementById('settings-panel');
  if (settingsPanel) settingsPanel.classList.remove('open');
  if (panel) panel.classList.toggle('open');
  if (panel && panel.classList.contains('open')) {
    renderProgressPanel();
    renderBookmarkPanel();
  }
}

function renderProgressPanel() {
  const container = document.getElementById('progress-details');
  if (!container) return;

  const volumes = window.CURRICULUM_DATA || {};
  if (!Object.keys(volumes).length) {
    container.innerHTML = '<p class="text-muted text-small">Progress data loading...</p>';
    return;
  }

  let html = '';
  for (const [vol, data] of Object.entries(volumes)) {
    const done = data.chapters.filter(c => AIEMasterclass.progress.completed?.[c.id]).length;
    const total = data.chapters.length;
    const pct = total > 0 ? Math.round((done / total) * 100) : 0;
    html += `
      <div style="margin-bottom:14px">
        <div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:4px">
          <span style="font-weight:600">${data.title}</span>
          <span class="text-muted">${done}/${total}</span>
        </div>
        <div class="progress-wrap"><div class="progress-bar" style="width:${pct}%"></div></div>
      </div>
    `;
  }
  container.innerHTML = html;
}

// ── PROGRESS EXPORT / IMPORT ────────────────────────────────────────
function exportProgress() {
  const data = {
    version: AIEMasterclass.version,
    exportDate: new Date().toISOString(),
    settings: AIEMasterclass.settings,
    progress: AIEMasterclass.progress,
    bookmarks: AIEMasterclass.bookmarks,
    notes: AIEMasterclass.notes
  };
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `aiem-progress-${new Date().toISOString().split('T')[0]}.json`;
  a.click();
  URL.revokeObjectURL(url);
}

function importProgress(file) {
  const reader = new FileReader();
  reader.onload = e => {
    try {
      const data = JSON.parse(e.target.result);
      if (data.settings) Object.assign(AIEMasterclass.settings, data.settings);
      if (data.progress) AIEMasterclass.progress = data.progress;
      if (data.bookmarks) AIEMasterclass.bookmarks = data.bookmarks;
      if (data.notes) AIEMasterclass.notes = data.notes;
      saveSettings(); saveProgress(); saveBookmarks(); saveAllNotes();
      initTheme(); initFontSize(); updateProgressDisplay(); updateNavProgress();
      alert('Progress imported successfully!');
    } catch(err) {
      alert('Invalid progress file. Please try again.');
    }
  };
  reader.readAsText(file);
}

// ── PRINT ──────────────────────────────────────────────────────────
function printChapter() {
  window.print();
}

// ── REVISION REMINDERS ─────────────────────────────────────────────
function checkRevisionReminders() {
  const reminders = AIEMasterclass.progress.revisionSchedule || {};
  const today = new Date().toDateString();
  const due = [];

  for (const [topic, dates] of Object.entries(reminders)) {
    if (dates.next && new Date(dates.next).toDateString() <= today) {
      due.push({ topic, next: dates.next });
    }
  }

  if (due.length > 0) {
    const banner = document.getElementById('revision-banner');
    if (banner) {
      banner.innerHTML = `📚 ${due.length} topic(s) due for revision today! <a href="revision.html">Review now →</a>`;
      banner.style.display = 'block';
    }
  }
}

function scheduleRevision(topicId, topicName) {
  if (!AIEMasterclass.progress.revisionSchedule) {
    AIEMasterclass.progress.revisionSchedule = {};
  }
  const today = new Date();
  const days = [1, 3, 7, 14, 30];
  const schedule = AIEMasterclass.progress.revisionSchedule[topicId] || { reviews: 0 };
  const reviewIdx = Math.min(schedule.reviews, days.length - 1);
  const nextDate = new Date(today);
  nextDate.setDate(nextDate.getDate() + days[reviewIdx]);
  
  AIEMasterclass.progress.revisionSchedule[topicId] = {
    name: topicName,
    lastReview: today.toISOString(),
    next: nextDate.toISOString(),
    reviews: (schedule.reviews || 0) + 1,
    intervals: days
  };
  saveProgress();
}

// ── UTILITY FUNCTIONS ───────────────────────────────────────────────
function formatDate(isoString) {
  if (!isoString) return '—';
  return new Date(isoString).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

function $(selector, parent) {
  return (parent || document).querySelector(selector);
}

function $$(selector, parent) {
  return Array.from((parent || document).querySelectorAll(selector));
}

// ── SYNTAX HIGHLIGHTING (lightweight inline) ───────────────────────
function highlightCode() {
  document.querySelectorAll('pre code:not(.highlighted)').forEach(block => {
    if (block.closest('[data-no-highlight]')) return;
    block.classList.add('highlighted');
    // Simple token-based highlighting for Python
    if (block.className.includes('python') || block.className.includes('py') || 
        block.closest('pre').dataset.lang === 'python') {
      block.innerHTML = highlightPython(block.textContent);
    } else if (block.className.includes('bash') || block.className.includes('sh') ||
               block.closest('pre').dataset.lang === 'bash') {
      block.innerHTML = highlightBash(block.textContent);
    }
  });
}

function escapeHtml(text) {
  return text.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}

function highlightPython(code) {
  const keywords = /\b(import|from|as|def|class|return|if|elif|else|for|while|in|not|and|or|is|True|False|None|try|except|finally|raise|with|yield|lambda|pass|break|continue|async|await|global|nonlocal|del|assert)\b/g;
  const strings = /("""[\s\S]*?"""|'''[\s\S]*?'''|"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')/g;
  const comments = /(#[^\n]*)/g;
  const decorators = /(@\w+)/g;
  const builtins = /\b(print|len|range|type|str|int|float|bool|list|dict|set|tuple|open|isinstance|hasattr|getattr|setattr|zip|map|filter|enumerate|sorted|any|all|sum|min|max|abs)\b/g;
  const numbers = /\b(\d+\.?\d*)\b/g;

  let escaped = escapeHtml(code);
  
  // Order matters: strings first, then comments, then keywords
  const tokens = [];
  let result = escaped;

  // Replace with placeholders to avoid re-processing.
  // IMPORTANT: placeholder uses \x00P{idx}P\x00 so the numeric index is
  // flanked by letter 'P' (\w), preventing the numbers regex from matching
  // the index digits (no \b word-boundary before a digit preceded by \w).
  function tokenize(pattern, className) {
    result = result.replace(pattern, (match) => {
      const idx = tokens.length;
      tokens.push(`<span class="${className}">${match}</span>`);
      return `\x00P${idx}P\x00`;
    });
  }

  tokenize(strings, 'str');
  tokenize(comments, 'cmt');
  tokenize(decorators, 'dec');
  tokenize(keywords, 'kw');
  tokenize(builtins, 'fn');
  tokenize(numbers, 'num');

  // Replace placeholders back
  result = result.replace(/\x00P(\d+)P\x00/g, (_, idx) => tokens[parseInt(idx)]);
  return result;
}

function highlightBash(code) {
  let escaped = escapeHtml(code);
  escaped = escaped.replace(/(#[^\n]*)/g, '<span class="cmt">$1</span>');
  escaped = escaped.replace(/\b(sudo|apt|pip|uv|git|cd|ls|mkdir|cp|mv|rm|cat|echo|curl|wget|python|python3|npm|npx|docker|ollama|uvicorn|pytest|ruff)\b/g, '<span class="kw">$1</span>');
  escaped = escaped.replace(/("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')/g, '<span class="str">$1</span>');
  return escaped;
}

// Run after DOM loads
document.addEventListener('DOMContentLoaded', highlightCode);

// ── GLOBAL API EXPORTS ─────────────────────────────────────────────
window.AIEM = {
  toggleTheme,
  toggleSettings,
  toggleProgress,
  markChapterComplete,
  exportProgress,
  importProgress,
  printChapter,
  scheduleRevision,
  openSearchModal,
  closeSearchModal
};
