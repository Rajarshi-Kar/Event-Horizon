export function Placeholder({ title }: { title: string }) {
  return (
    <div className="space-y-2">
      <h1 className="text-xl font-semibold">{title}</h1>
      <div className="rounded-xl border border-border bg-card p-8 text-center text-text-secondary text-sm">
        {title} is on the roadmap — not implemented yet.
      </div>
    </div>
  );
}
