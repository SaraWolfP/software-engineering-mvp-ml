/**
 * historico.js
 * Histórico de predições: listagem paginada, filtro, seleção e remoção.
 *
 * A listagem usa os parâmetros de consulta da API (filtro e paginação) em vez
 * de trazer tudo e filtrar no navegador — quem decide o recorte é o back-end.
 */

/* ── Estado do módulo ───────────────────────────────────────── */

/** Página corrente do histórico. @type {number} */
let paginaHistorico = 1;

/** Metadados da última página carregada. @type {Object} */
let paginacaoHistorico = { pagina: 1, total_paginas: 1, total: 0 };

/** ID da predição exibida no card de resultado. @type {number|null} */
let predicaoSelecionadaId = null;

/** Itens por página no histórico. */
const ITENS_POR_PAGINA_HISTORICO = 6;

/* ── Renderização ───────────────────────────────────────────── */

/**
 * Destaca na tabela a linha da predição exibida no card de resultado.
 *
 * @param {number|null} id
 */
function marcarLinhaSelecionada(id) {
  predicaoSelecionadaId = id;
  document.querySelectorAll('#tbody-historico tr').forEach((tr) => {
    tr.classList.toggle('selecionado', Number(tr.dataset.id) === id);
  });
}

/**
 * Renderiza as predições na tabela do histórico.
 *
 * @param {Array<Object>} predicoes
 */
function renderizarHistorico(predicoes) {
  const tbody = document.getElementById('tbody-historico');
  const tabela = document.getElementById('tabela-historico');
  const vazio = document.getElementById('historico-vazio');

  tbody.innerHTML = '';
  const temDados = predicoes.length > 0;
  vazio.classList.toggle('d-none', temDados);
  tabela.classList.toggle('d-none', !temDados);
  document.getElementById('badge-total-historico').textContent = paginacaoHistorico.total;

  predicoes.forEach((predicao) => {
    const apresentacao = APRESENTACAO_RESULTADO[predicao.resultado];
    const { entradas } = predicao;

    const tr = document.createElement('tr');
    tr.dataset.id = predicao.id;
    tr.classList.toggle('selecionado', predicao.id === predicaoSelecionadaId);
    tr.innerHTML = `
      <td class="text-muted">${predicao.id}</td>
      <td>
        <span class="fw-semibold">${escHtml(formatarAtributo('valor_credito', entradas.valor_credito))}</span>
        <span class="text-muted">· ${entradas.duracao_meses} meses</span><br/>
        <small class="text-muted">${escHtml(formatarAtributo('finalidade', entradas.finalidade))}
          · ${escHtml(formatarDataHora(predicao.criada_em))}</small>
      </td>
      <td><span class="badge badge-veredito ${apresentacao.classe}">${apresentacao.titulo}</span></td>
      <td class="text-end">
        <button class="btn-danger-sm btn-remover-predicao" data-id="${predicao.id}"
                title="Remover do histórico" aria-label="Remover predição ${predicao.id}">
          <i class="bi bi-trash3"></i>
        </button>
      </td>`;

    tr.addEventListener('click', (evento) => {
      if (evento.target.closest('.btn-remover-predicao')) return;
      selecionarPredicao(predicao.id);
    });

    tbody.appendChild(tr);
  });

  tbody.querySelectorAll('.btn-remover-predicao').forEach((botao) => {
    botao.addEventListener('click', () => confirmarRemocao(Number(botao.dataset.id)));
  });

  renderizarPaginacao();
}

/** Atualiza o rodapé de paginação. */
function renderizarPaginacao() {
  const rodape = document.getElementById('paginacao-historico');
  const { pagina, total_paginas: totalPaginas, total } = paginacaoHistorico;

  rodape.classList.toggle('d-none', totalPaginas <= 1);
  document.getElementById('paginacao-info').textContent =
    `Página ${pagina} de ${totalPaginas} · ${total} predições`;
  document.getElementById('btn-pagina-anterior').disabled = pagina <= 1;
  document.getElementById('btn-pagina-proxima').disabled = pagina >= totalPaginas;
}

/* ── Ações ──────────────────────────────────────────────────── */

/**
 * Recarrega o histórico a partir da API.
 *
 * @param {number} [pagina=paginaHistorico]
 */
async function recarregarHistorico(pagina = paginaHistorico) {
  try {
    const resposta = await listarPredicoes({
      resultado: document.getElementById('filtro-resultado').value,
      pagina,
      por_pagina: ITENS_POR_PAGINA_HISTORICO,
    });

    // Ao remover o último item de uma página, volta para a anterior.
    if (resposta.itens.length === 0 && pagina > 1) {
      await recarregarHistorico(pagina - 1);
      return;
    }

    paginaHistorico = pagina;
    paginacaoHistorico = resposta.paginacao;
    renderizarHistorico(resposta.itens);
  } catch (erro) {
    mostrarToast(erro.message, 'danger');
  }
}

/**
 * Exibe no card de resultado uma predição do histórico.
 *
 * @param {number} id
 */
async function selecionarPredicao(id) {
  try {
    mostrarResultado(await buscarPredicao(id));
  } catch (erro) {
    mostrarToast(erro.message, 'danger');
  }
}

/**
 * Pede confirmação e remove uma predição do histórico.
 *
 * @param {number} id
 */
async function confirmarRemocao(id) {
  if (!window.confirm(`Remover a predição nº ${id} do histórico?`)) return;

  try {
    await removerPredicao(id);
    if (id === predicaoSelecionadaId) {
      predicaoSelecionadaId = null;
      limparResultado();
    }
    await recarregarHistorico();
    mostrarToast(`Predição nº ${id} removida.`, 'success');
  } catch (erro) {
    mostrarToast(erro.message, 'danger');
  }
}

/** Registra os controles do histórico: filtro e paginação. */
function registrarControlesHistorico() {
  document.getElementById('filtro-resultado').addEventListener('change', () => recarregarHistorico(1));
  document.getElementById('btn-pagina-anterior').addEventListener('click', () => recarregarHistorico(paginaHistorico - 1));
  document.getElementById('btn-pagina-proxima').addEventListener('click', () => recarregarHistorico(paginaHistorico + 1));
}
