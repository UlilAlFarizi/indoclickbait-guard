import { CheckCircle2, MinusCircle, XCircle } from 'lucide-react';
import type { TestCaseStatus, TestingStreamCase } from '../types/api';

const HEADERS = ['#', 'Category', 'Suite File', 'Test Case', 'Status'];

function StatusBadge({ status }: { status: TestCaseStatus }) {
  if (status === 'PASSED') {
    return (
      <span className="inline-flex items-center gap-1 rounded border border-emerald-300 bg-emerald-50 px-2 py-0.5 text-[11px] font-bold text-emerald-900">
        <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
        PASSED
      </span>
    );
  }
  if (status === 'FAILED') {
    return (
      <span className="inline-flex items-center gap-1 rounded border border-red-300 bg-red-50 px-2 py-0.5 text-[11px] font-bold text-red-900">
        <XCircle className="h-3 w-3" aria-hidden="true" />
        FAILED
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded border border-slate-300 bg-slate-100 px-2 py-0.5 text-[11px] font-bold text-slate-700">
      <MinusCircle className="h-3 w-3" aria-hidden="true" />
      SKIPPED
    </span>
  );
}

export function TestingCaseTable({ cases }: { cases: TestingStreamCase[] }) {
  return (
    <div className="max-h-96 overflow-auto rounded border border-slate-300 bg-white">
      <table className="w-full min-w-180 border-collapse text-left text-xs">
        <caption className="sr-only">Log eksekusi live Pytest per test case</caption>
        <thead className="sticky top-0 bg-slate-800 text-slate-100">
          <tr>
            {HEADERS.map((header) => (
              <th key={header} scope="col" className="px-3 py-2 font-semibold whitespace-nowrap">
                {header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {cases.map((item) => (
            <tr key={item.nodeid} className="animate-editorial-row border-t border-slate-200 even:bg-slate-50">
              <td className="px-3 py-1.5 text-slate-600 tabular-nums">{item.index}</td>
              <td className="px-3 py-1.5 font-semibold whitespace-nowrap text-[#1E3A8A]">{item.category}</td>
              <td className="px-3 py-1.5 whitespace-nowrap text-slate-600">{item.file}</td>
              <td className="px-3 py-1.5 break-all text-slate-900">{item.test_name}</td>
              <td className="px-3 py-1.5 whitespace-nowrap">
                <StatusBadge status={item.status} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
