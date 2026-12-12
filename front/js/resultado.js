/**
 * resultado.js
 * Card com o resultado da classificação.
 *
 * Mostra a classe prevista pelo modelo e um resumo do pedido. É usado tanto
 * logo após POST /predicoes/ quanto ao clicar numa linha do histórico.
 */

/** Textos e ícones de cada resultado possível. */
const APRESENTACAO_RESULTADO = {
  BOM: {
    classe: 'veredito-bom',
    icone: 'bi-hand-thumbs-up-fill',
    titulo: 'Bom pagador',
    subtitulo: 'Risco baixo de inadimplência',
  },
  MAU: {
    classe: 'veredito-mau',
    icone: 'bi-exclamation-octagon-fill',
    titulo: 'Mau pagador',
    subtitulo: 'Risco alto de inadimplência',
  },
};

/** Atributos resumidos no card, na ordem de exibição. */
const ATRIBUTOS_RESUMO = [
  'valor_credito', 'duracao_meses', 'finalidade',
  'status_conta_corrente', 'historico_credito', 'idade',
];

/**
 * Formata o valor de um atributo para exibição.
 *
 * @param {string} nome
 * @param {number|string} valor
 * @returns {string}
 */
function formatarAtributo(nome, valor) {
  if (nome === 'valor_credito') return `${Number(valor).toLocaleString('pt-BR')} DM`;
  if (nome === 'duracao_meses') return `${valor} meses`;
  if (nome === 'idade') return `${valor} anos`;
  return typeof valor === 'string' ? rotuloOpcao(nome, valor) : String(valor);
}

/**
 * Formata a data ISO da predição no fuso do navegador.
 *
 * @param {string} iso - Ex: '2026-12-12T15:59:49Z'
 * @returns {string} Ex: '12/12/2026 12:59'
 */
function formatarDataHora(iso) {
  return new Date(iso).toLocaleString('pt-BR', { dateStyle: 'short', timeStyle: 'short' });
}

/**
 * Exibe uma predição no card de resultado.
 *
 * @param {Object} predicao - Resposta de POST ou GET /predicoes/
 */
function mostrarResultado(predicao) {
  const apresentacao = APRESENTACAO_RESULTADO[predicao.resultado];

  const detalhes = ATRIBUTOS_RESUMO.map((nome) => {
    const definicao = definicaoAtributo(nome);
    return `
      <div class="detalhe-item">
        <span class="detalhe-rotulo">${escHtml(definicao ? definicao.atributo.rotulo : nome)}</span>
        <span class="detalhe-valor">${escHtml(formatarAtributo(nome, predicao.entradas[nome]))}</span>
      </div>`;
  }).join('');

  const container = document.getElementById('resultado-predicao');
  container.innerHTML = `
    <div class="veredito-card ${apresentacao.classe}">
      <div class="d-flex align-items-center gap-3">
        <i class="bi ${apresentacao.icone} veredito-icone"></i>
        <div>
          <span class="veredito-titulo">${apresentacao.titulo}</span>
          <span class="veredito-subtitulo">${apresentacao.subtitulo}</span>
        </div>
      </div>
      <p class="veredito-mensagem mt-3 mb-0">
        Predição nº <strong>${predicao.id}</strong>, feita em ${escHtml(formatarDataHora(predicao.criada_em))}
        pelo modelo <code>${escHtml(predicao.modelo_sha256.slice(0, 12))}</code> carregado no back-end.
      </p>
    </div>
    <div class="detalhes-pedido">${detalhes}</div>
    <p class="nota-academica">
      <i class="bi bi-mortarboard me-1"></i>
      Exercício acadêmico com dados de crédito alemães dos anos 1970.
      Não use para decisões reais.
    </p>`;

  document.getElementById('resultado-vazio').classList.add('d-none');
  container.classList.remove('d-none');
  marcarLinhaSelecionada(predicao.id);
}

/** Volta o card de resultado ao estado vazio. */
function limparResultado() {
  document.getElementById('resultado-predicao').classList.add('d-none');
  document.getElementById('resultado-vazio').classList.remove('d-none');
}
