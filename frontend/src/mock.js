// Fake event stream so the UI works without the backend.
const steps = [
  [500, { type: 'progress', agent: 'planner', label: 'PlannerAgent: splitting topic into 4 research questions' }],
  [2200, { type: 'progress', agent: 'search', label: 'SearchAgent: querying paper databases' }],
  [1200, { type: 'progress', agent: 'search', label: 'SearchAgent: found 18 candidate papers' }],
  [2200, { type: 'progress', agent: 'reader', label: 'ReaderAgent: chunking and indexing PDFs' }],
  [2400, { type: 'progress', agent: 'analyst', label: 'AnalystAgent: clustering papers by theme' }],
  [2200, { type: 'progress', agent: 'writer', label: 'WriterAgent: drafting literature review' }],
  [2600, { type: 'progress', agent: 'critic', label: 'CriticAgent: verifying claims against sources' }],
  [
    2200,
    {
      type: 'result',
      review:
        'Recent work shows graph neural networks are effective at modelling molecular structure, with message-passing architectures consistently outperforming fingerprint baselines [1][2].\n\nSeveral studies extend this idea to drug-target interaction prediction, where attention over atom neighbourhoods improves interpretability [3]. However, evaluation protocols differ widely between papers, which makes direct comparison hard [4].\n\nOpen problems include generalisation to unseen scaffolds and the cost of labelled assay data. Self-supervised pretraining is the most promising direction so far [5].',
      ranking: [
        { title: 'Message Passing Neural Networks for Molecules', url: 'https://example.com/1' },
        { title: 'Attention-based DTI Prediction', url: 'https://example.com/2' },
        { title: 'Self-Supervised Pretraining on Molecular Graphs', url: 'https://example.com/3' },
        { title: 'Benchmarking GNNs for Drug Discovery', url: 'https://example.com/4' },
        { title: 'Scaffold Splits and Generalisation', url: 'https://example.com/5' },
        { title: 'Explainable GNNs in Cheminformatics', url: 'https://example.com/6' },
        { title: 'Low-Data Regimes for Property Prediction', url: 'https://example.com/7' },
      ],
      sources: [
        { ref: 1, paper_title: 'Message Passing Neural Networks for Molecules', page: 3, text: 'Message passing unifies several graph models under one framework.' },
        { ref: 3, paper_title: 'Attention-based DTI Prediction', page: 5, text: 'Attention weights highlight atoms that drive binding predictions.' },
        { ref: 5, paper_title: 'Self-Supervised Pretraining on Molecular Graphs', page: 2, text: 'Pretraining improves results on small downstream datasets.' },
      ],
      critique: [
        { claim: 'Message-passing GNNs outperform fingerprint baselines.', status: 'supported', reason: 'Backed by results in source [1].', evidence: [] },
        { claim: 'Attention improves interpretability.', status: 'partially_supported', reason: 'Source [3] shows this only on one dataset.', evidence: [] },
        { claim: 'Self-supervised pretraining is the most promising direction.', status: 'unsupported', reason: 'No retrieved chunk makes this comparison.', evidence: [] },
      ],
    },
  ],
]

export function runMock(emit) {
  let t = 0
  const timers = steps.map(([delay, event]) => {
    t += delay
    return setTimeout(() => emit(event), t)
  })
  return () => timers.forEach(clearTimeout)
}
