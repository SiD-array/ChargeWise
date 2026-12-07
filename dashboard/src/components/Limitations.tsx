interface Props {
  repoUrl?: string;
}

export function Limitations({
  repoUrl = "https://github.com/SiD-array/ChargeWise",
}: Props) {
  return (
    <section id="limits" className="section-pad pb-24">
      <p className="text-sm uppercase tracking-[0.2em] text-mist/70">Limitations & next steps</p>
      <h2 className="mt-2 font-display text-3xl font-semibold sm:text-4xl">
        What this demo is — and is not
      </h2>

      <div className="mt-8 grid gap-4 md:grid-cols-2">
        <article className="panel p-5">
          <h3 className="font-display text-lg">Honest limits</h3>
          <ul className="mt-3 space-y-2 text-sm muted">
            <li>Prices and sessions are <strong className="text-foam">synthetic</strong>.</li>
            <li>Single station, four ports, one day episodes.</li>
            <li>Day-ahead prices are known for the whole day (strong assumption).</li>
            <li>Discrete charge levels only; Oracle uses continuous power (unfair upper bound).</li>
            <li>
              On these 100 days, PPO did not beat the cheapest-hours heuristic — and the dashboard
              says so.
            </li>
          </ul>
        </article>
        <article className="panel p-5">
          <h3 className="font-display text-lg">What a real system would add</h3>
          <ul className="mt-3 space-y-2 text-sm muted">
            <li>Real tariff / ISO price feeds and uncertain arrivals.</li>
            <li>Multi-site fleets, battery degradation, driver preferences.</li>
            <li>Online re-planning when cars arrive late or leave early.</li>
            <li>Safety constraints and operator override UX.</li>
            <li>Richer action spaces or model-based planners beside RL.</li>
          </ul>
        </article>
      </div>

      <div className="mt-8 flex flex-wrap gap-3">
        <a className="btn-primary" href={repoUrl} target="_blank" rel="noreferrer">
          View repository
        </a>
        <a className="btn" href={`${repoUrl}/blob/main/docs/LEARN.md`} target="_blank" rel="noreferrer">
          Read LEARN.md
        </a>
        <a
          className="btn"
          href={`${repoUrl}/blob/main/docs/INTERVIEW_QA.md`}
          target="_blank"
          rel="noreferrer"
        >
          Interview Q&A
        </a>
      </div>
    </section>
  );
}
