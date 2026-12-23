import type { Page } from "./api";

export function Pager({ page, onChange }: { page: Page<unknown>; onChange: (offset: number) => void }) {
  const { offset, limit, total } = page;
  return (
    <div className="row">
      <button disabled={offset === 0} onClick={() => onChange(Math.max(0, offset - limit))}>
        Previous
      </button>
      <span>
        {total ? offset + 1 : 0}-{Math.min(offset + limit, total)} of {total}
      </span>
      <button disabled={offset + limit >= total} onClick={() => onChange(offset + limit)}>
        Next
      </button>
    </div>
  );
}
