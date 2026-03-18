import { RefreshCw } from 'lucide-react'

interface Props {
  onClick: () => void
  isFetching?: boolean
}

export default function RefreshButton({ onClick, isFetching }: Props) {
  return (
    <button
      onClick={onClick}
      disabled={isFetching}
      title="Refresh"
      className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-gray-200 text-gray-500 hover:bg-gray-50 disabled:opacity-40 text-sm transition-colors"
    >
      <RefreshCw size={14} className={isFetching ? 'animate-spin' : ''} />
      {isFetching ? 'Refreshing…' : 'Refresh'}
    </button>
  )
}
