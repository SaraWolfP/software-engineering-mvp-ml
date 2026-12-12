/**
 * modelo.js
 * Faixa escura do topo: o que está carregado no back-end e quão bem funciona.
 *
 * Os números vêm de GET /modelo/, que os lê dos metadados gerados pelo
 * notebook. A interface não guarda nenhum valor fixo: trocar o modelo na API
 * atualiza esta faixa sozinho.
 */

/**
 * Formata uma fração como percentual em pt-BR.
 *
 * @param {number} valor - Ex: 0.8
 * @param {number} [casas=1]
 * @returns {string} Ex: "80,0%"
 */
function formatarPercentual(valor, casas = 1) {
  return `${(valor * 100).toFixed(casas).replace('.', ',')}%`;
}

/**
 * Monta o HTML de um card da faixa do modelo.
 *
 * @param {{rotulo: string, valor: string, sub: string, ajuda: string, cor: string}} card
 * @returns {string}
 */
function htmlCardModelo({ rotulo, valor, sub, ajuda, cor }) {
  return `
    <div class="col-sm-6 col-xl-3">
      <div class="card indicador-card" style="--cor-indicador:${cor}">
        <div class="card-body">
          <p class="indicador-rotulo">
            ${escHtml(rotulo)}
            <i class="bi bi-info-circle indicador-ajuda" tabindex="0"
               data-bs-toggle="tooltip" data-bs-custom-class="tooltip-ajuda"
               data-bs-title="${escHtml(ajuda)}"></i>
          </p>
          <p class="indicador-valor">${escHtml(valor)}</p>
          <p class="indicador-sub">${escHtml(sub)}</p>
        </div>
      </div>
    </div>`;
}

/**
 * Ativa os tooltips do Bootstrap dentro de um elemento.
 *
 * @param {HTMLElement} raiz
 */
function ativarTooltips(raiz) {
  raiz.querySelectorAll('[data-bs-toggle="tooltip"]').forEach((el) => {
    bootstrap.Tooltip.getOrCreateInstance(el);
  });
}

/**
 * Renderiza a faixa com algoritmo e métricas do modelo.
 *
 * @param {Object} modelo - Resposta de GET /modelo/
 */
function renderizarFaixaModelo(modelo) {
  const faixa = document.getElementById('faixa-modelo');
  const metricas = modelo.metricas_teste;

  const cards = [
    {
      rotulo: 'Algoritmo',
      valor: modelo.algoritmo === 'SVM' ? 'SVM linear' : modelo.algoritmo,
      sub: `Escolhido entre KNN, Árvore, Naive Bayes e SVM`,
      ajuda: `Máquina de Vetores de Suporte. Hiperparâmetros: ${modelo.hiperparametros}. `
        + 'Venceu a comparação por validação cruzada no notebook.',
      cor: 'var(--teal)',
    },
    {
      rotulo: 'Recall',
      valor: formatarPercentual(metricas.recall, 0),
      sub: 'Dos maus pagadores, quantos o modelo encontra',
      ajuda: 'Deixar passar um mau pagador é o erro mais caro do problema. '
        + 'Mínimo exigido pelo teste automatizado: 70%.',
      cor: 'var(--red)',
    },
    {
      rotulo: 'F1 · mau pagador',
      valor: metricas.f1.toFixed(2).replace('.', ','),
      sub: 'Equilíbrio entre precisão e recall',
      ajuda: 'Média harmônica entre precisão e recall da classe "mau pagador". '
        + 'Foi a métrica usada para escolher o modelo. Mínimo exigido: 0,60.',
      cor: 'var(--amber)',
    },
    {
      rotulo: 'Acurácia',
      valor: formatarPercentual(metricas.acuracia),
      sub: 'Em 200 clientes que o modelo nunca viu',
      ajuda: 'Aprovar todos os pedidos já acertaria 70%: por isso a acurácia sozinha engana '
        + 'nesta base. Mínimo exigido: 70%.',
      cor: 'var(--green)',
    },
  ];

  faixa.innerHTML = cards.map(htmlCardModelo).join('');
  ativarTooltips(faixa);

  const selo = document.getElementById('modelo-integridade');
  selo.innerHTML = `<i class="bi bi-patch-check-fill me-1"></i>SHA-256 ${escHtml(modelo.sha256.slice(0, 12))}…`;
  selo.setAttribute('data-bs-toggle', 'tooltip');
  selo.setAttribute('data-bs-custom-class', 'tooltip-ajuda');
  selo.setAttribute('data-bs-title',
    'A API conferiu o hash do arquivo do modelo antes de carregá-lo. '
    + `Treinado com scikit-learn ${modelo.versoes.scikit_learn}.`);
  bootstrap.Tooltip.getOrCreateInstance(selo);
}

/**
 * Carrega os metadados do modelo e atualiza a faixa.
 */
async function carregarModelo() {
  try {
    renderizarFaixaModelo(await buscarModelo());
  } catch (erro) {
    document.getElementById('modelo-integridade').textContent = 'Indisponível';
    mostrarToast(erro.message, 'danger');
  }
}
