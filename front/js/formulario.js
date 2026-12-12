/**
 * formulario.js
 * Formulário do pedido de crédito: montagem, exemplos e envio.
 *
 * Os campos não estão escritos no HTML. Eles são montados a partir de
 * GET /modelo/atributos, que traz nome, faixa e opções de cada atributo.
 * Assim o formulário nunca oferece um valor que a API recusaria, e uma
 * mudança no catálogo do back-end aparece aqui sem editar a interface.
 * Este módulo decide só a disposição: em que grupo cada campo aparece.
 */

/* ── Estado do módulo ───────────────────────────────────────── */

/** Catálogo de atributos recebido da API. @type {{numericos: Array, categoricos: Array}|null} */
let catalogoAtributos = null;

/** Disposição dos campos na tela, por grupo. */
const GRUPOS_FORMULARIO = [
  {
    titulo: 'Crédito solicitado',
    icone: 'bi-cash-coin',
    campos: ['valor_credito', 'duracao_meses', 'finalidade', 'taxa_parcela_renda', 'outros_devedores'],
  },
  {
    titulo: 'Situação financeira',
    icone: 'bi-wallet2',
    campos: ['status_conta_corrente', 'poupanca', 'historico_credito', 'patrimonio',
      'creditos_existentes', 'outros_parcelamentos'],
  },
  {
    titulo: 'Perfil do cliente',
    icone: 'bi-person',
    campos: ['idade', 'dependentes', 'emprego', 'tempo_emprego', 'moradia', 'tempo_residencia'],
  },
];

/** Pedidos de exemplo, os mesmos usados nos testes de integração da API. */
const EXEMPLOS = {
  bom: {
    duracao_meses: 12, valor_credito: 2000, taxa_parcela_renda: 2,
    tempo_residencia: 4, idade: 45, creditos_existentes: 1, dependentes: 1,
    status_conta_corrente: 'A14', historico_credito: 'A34', finalidade: 'A43',
    poupanca: 'A64', tempo_emprego: 'A75', outros_devedores: 'A101',
    patrimonio: 'A121', outros_parcelamentos: 'A143', moradia: 'A152', emprego: 'A173',
  },
  mau: {
    duracao_meses: 48, valor_credito: 12000, taxa_parcela_renda: 4,
    tempo_residencia: 4, idade: 22, creditos_existentes: 1, dependentes: 1,
    status_conta_corrente: 'A11', historico_credito: 'A31', finalidade: 'A40',
    poupanca: 'A61', tempo_emprego: 'A72', outros_devedores: 'A101',
    patrimonio: 'A124', outros_parcelamentos: 'A143', moradia: 'A151', emprego: 'A173',
  },
};

/* ── Consultas ao catálogo ──────────────────────────────────── */

/**
 * Procura a definição de um atributo no catálogo.
 *
 * @param {string} nome
 * @returns {{atributo: Object, tipo: 'numerico'|'categorico'}|null}
 */
function definicaoAtributo(nome) {
  if (!catalogoAtributos) return null;

  const numerico = catalogoAtributos.numericos.find((a) => a.nome === nome);
  if (numerico) return { atributo: numerico, tipo: 'numerico' };

  const categorico = catalogoAtributos.categoricos.find((a) => a.nome === nome);
  return categorico ? { atributo: categorico, tipo: 'categorico' } : null;
}

/**
 * Traduz o código de uma opção categórica para o rótulo em português.
 *
 * @param {string} nome - Nome do atributo (ex: 'finalidade')
 * @param {string} codigo - Código do dataset (ex: 'A43')
 * @returns {string} Rótulo, ou o próprio código se não for encontrado
 */
function rotuloOpcao(nome, codigo) {
  const definicao = definicaoAtributo(nome);
  const opcao = definicao?.atributo.opcoes?.find((o) => o.valor === codigo);
  return opcao ? opcao.rotulo : codigo;
}

/* ── Montagem do formulário ─────────────────────────────────── */

/**
 * HTML de um campo numérico.
 *
 * @param {Object} atributo - Definição vinda do catálogo
 * @returns {string}
 */
function htmlCampoNumerico(atributo) {
  const faixa = `De ${atributo.minimo.toLocaleString('pt-BR')} a ${atributo.maximo.toLocaleString('pt-BR')}`
    + (atributo.unidade ? ` ${atributo.unidade}.` : '.');
  const ajuda = atributo.ajuda ? `${atributo.ajuda} ${faixa}` : faixa;
  return `
    <label for="campo-${atributo.nome}" class="form-label">${escHtml(atributo.rotulo)}</label>
    <input type="number" class="form-control" id="campo-${atributo.nome}" name="${atributo.nome}"
           min="${atributo.minimo}" max="${atributo.maximo}" step="1" required
           placeholder="${atributo.minimo} a ${atributo.maximo}" />
    <small class="form-text">${escHtml(ajuda)}</small>`;
}

/**
 * HTML de um campo categórico.
 *
 * @param {Object} atributo - Definição vinda do catálogo
 * @returns {string}
 */
function htmlCampoCategorico(atributo) {
  const opcoes = atributo.opcoes
    .map((o) => `<option value="${escHtml(o.valor)}">${escHtml(o.rotulo)}</option>`)
    .join('');
  return `
    <label for="campo-${atributo.nome}" class="form-label">${escHtml(atributo.rotulo)}</label>
    <select class="form-select" id="campo-${atributo.nome}" name="${atributo.nome}" required>
      <option value="" selected disabled>Selecione…</option>
      ${opcoes}
    </select>`;
}

/**
 * Monta os campos do formulário a partir do catálogo.
 *
 * Um atributo que o catálogo traga e que não esteja em nenhum grupo vai para
 * um grupo "Outros", para que nunca falte um campo obrigatório na tela.
 *
 * @param {{numericos: Array, categoricos: Array}} catalogo
 */
function montarFormulario(catalogo) {
  catalogoAtributos = catalogo;

  const todos = [...catalogo.numericos, ...catalogo.categoricos].map((a) => a.nome);
  const agrupados = new Set(GRUPOS_FORMULARIO.flatMap((g) => g.campos));
  const restantes = todos.filter((nome) => !agrupados.has(nome));
  const grupos = restantes.length
    ? [...GRUPOS_FORMULARIO, { titulo: 'Outros', icone: 'bi-three-dots', campos: restantes }]
    : GRUPOS_FORMULARIO;

  const html = grupos.map((grupo) => {
    const campos = grupo.campos
      .map((nome) => definicaoAtributo(nome))
      .filter(Boolean)
      .map(({ atributo, tipo }) => `
        <div class="col-md-6">
          ${tipo === 'numerico' ? htmlCampoNumerico(atributo) : htmlCampoCategorico(atributo)}
        </div>`)
      .join('');

    return `
      <h3 class="grupo-titulo"><i class="bi ${grupo.icone} me-2"></i>${escHtml(grupo.titulo)}</h3>
      <div class="row g-3">${campos}</div>`;
  }).join('');

  document.getElementById('campos-pedido').innerHTML = html;
}

/* ── Leitura, preenchimento e validação ─────────────────────── */

/**
 * Lê os valores do formulário no formato esperado por POST /predicoes/.
 *
 * @returns {Object<string, number|string>}
 */
function lerPedido() {
  const pedido = {};

  catalogoAtributos.numericos.forEach(({ nome }) => {
    const valor = document.getElementById(`campo-${nome}`).value;
    pedido[nome] = valor === '' ? '' : Number(valor);
  });

  catalogoAtributos.categoricos.forEach(({ nome }) => {
    pedido[nome] = document.getElementById(`campo-${nome}`).value;
  });

  return pedido;
}

/**
 * Preenche o formulário com um pedido.
 *
 * @param {Object<string, number|string>} pedido
 */
function preencherFormulario(pedido) {
  Object.entries(pedido).forEach(([nome, valor]) => {
    const campo = document.getElementById(`campo-${nome}`);
    if (campo) campo.value = valor;
  });
  esconderErroPedido();
}

/** Volta o formulário ao estado inicial. */
function limparFormulario() {
  document.getElementById('form-pedido').reset();
  esconderErroPedido();
}

/**
 * Verifica o formulário antes de enviar.
 *
 * É só uma conveniência para responder rápido: quem decide é a API, que
 * valida tudo de novo e devolve 400 se algo estiver fora das regras.
 *
 * @returns {string|null} Mensagem de erro, ou null se estiver tudo certo
 */
function validarFormulario() {
  const invalido = document.querySelector('#form-pedido :invalid');
  if (!invalido) return null;

  const rotulo = document.querySelector(`label[for="${invalido.id}"]`)?.textContent || invalido.name;
  return invalido.value === ''
    ? `Preencha o campo "${rotulo}".`
    : `O campo "${rotulo}" está fora da faixa aceita (${invalido.min} a ${invalido.max}).`;
}

/** @param {string} mensagem */
function mostrarErroPedido(mensagem) {
  const erroEl = document.getElementById('pedido-erro');
  erroEl.textContent = mensagem;
  erroEl.classList.remove('d-none');
}

function esconderErroPedido() {
  document.getElementById('pedido-erro').classList.add('d-none');
}

/* ── Envio ──────────────────────────────────────────────────── */

/**
 * Valida, envia o pedido para a API e exibe o resultado.
 *
 * @param {SubmitEvent} evento
 */
async function enviarPedido(evento) {
  evento.preventDefault();
  esconderErroPedido();

  const erro = validarFormulario();
  if (erro) {
    mostrarErroPedido(erro);
    return;
  }

  const botao = document.getElementById('btn-classificar');
  botao.disabled = true;
  botao.innerHTML = '<span class="spinner-border spinner-border-sm me-1"></span>Classificando…';

  try {
    const predicao = await criarPredicao(lerPedido());
    mostrarResultado(predicao);
    await recarregarHistorico(1);
    mostrarToast(`Predição nº ${predicao.id}: ${predicao.rotulo}.`, 'success');
  } catch (erroApi) {
    mostrarErroPedido(erroApi.message);
  } finally {
    botao.disabled = false;
    botao.innerHTML = '<i class="bi bi-cpu me-1"></i>Classificar pedido';
  }
}

/**
 * Carrega o catálogo, monta o formulário e registra os handlers.
 */
async function iniciarFormulario() {
  try {
    montarFormulario(await buscarAtributos());
  } catch (erro) {
    document.getElementById('campos-pedido').innerHTML = '';
    mostrarErroPedido(erro.message);
    document.getElementById('btn-classificar').disabled = true;
    return;
  }

  document.getElementById('form-pedido').addEventListener('submit', enviarPedido);
  document.getElementById('btn-exemplo-bom').addEventListener('click', () => preencherFormulario(EXEMPLOS.bom));
  document.getElementById('btn-exemplo-mau').addEventListener('click', () => preencherFormulario(EXEMPLOS.mau));
  document.getElementById('btn-limpar').addEventListener('click', limparFormulario);
}
