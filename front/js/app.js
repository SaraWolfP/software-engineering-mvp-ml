/**
 * app.js
 * Ponto de entrada da aplicação: utilitários compartilhados, registro dos
 * handlers e carga inicial.
 *
 * Carregado por último, depois de api.js, modelo.js, formulario.js,
 * resultado.js e historico.js — a ordem das tags <script> no index.html
 * importa, já que os módulos compartilham funções pelo escopo global.
 */

/* ── Utilitários compartilhados ─────────────────────────────── */

/**
 * Escapa caracteres especiais HTML para prevenir XSS.
 *
 * @param {string} str
 * @returns {string}
 */
function escHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

/**
 * Exibe um toast de feedback no canto inferior direito.
 *
 * @param {string} mensagem - Texto a exibir
 * @param {'success'|'danger'|'warning'|'info'} [tipo='success']
 */
function mostrarToast(mensagem, tipo = 'success') {
  const toastEl = document.getElementById('app-toast');
  const msgEl = document.getElementById('toast-mensagem');
  if (!toastEl || !msgEl) return;

  toastEl.classList.remove('bg-success', 'bg-danger', 'bg-warning', 'bg-info', 'text-dark');
  toastEl.classList.add(`bg-${tipo}`);
  toastEl.classList.toggle('text-dark', tipo === 'warning');

  msgEl.textContent = mensagem;

  // Mensagens de erro ficam mais tempo na tela: costumam ser mais longas.
  const duracao = tipo === 'danger' ? 6000 : 3500;
  bootstrap.Toast.getOrCreateInstance(toastEl, { delay: duracao }).show();
}

/* ── Ajustes de ambiente ────────────────────────────────────── */

/**
 * Aponta o link do Swagger para o host correto.
 *
 * Servido por nginx, a API fica atrás do proxy em /api; aberto em
 * desenvolvimento, fica no Flask em 127.0.0.1:5000.
 */
function ajustarLinkSwagger() {
  const link = document.getElementById('link-swagger');
  if (!link) return;

  link.href = API_BASE.startsWith('http')
    ? `${API_BASE}/apidocs`
    : `${window.location.origin}/api/apidocs`;
}

/* ── Inicialização ──────────────────────────────────────────── */

document.addEventListener('DOMContentLoaded', async () => {
  ajustarLinkSwagger();
  registrarControlesHistorico();

  // O formulário precisa do catálogo antes do histórico, que usa os rótulos
  // das opções para exibir a finalidade de cada pedido.
  await Promise.all([carregarModelo(), iniciarFormulario()]);
  await recarregarHistorico(1);
});
