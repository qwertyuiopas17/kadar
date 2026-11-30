const COLORS = {
  stable: 'bg-green-100 text-green-800 border-green-300',
  watch: 'bg-yellow-100 text-yellow-800 border-yellow-300',
  amber: 'bg-orange-100 text-orange-800 border-orange-300',
  red: 'bg-red-100 text-red-800 border-red-300',
};

export default function LevelBadge({ level, className = '' }) {
  return (
    <span className={`inline-flex items-center px-3 py-1 rounded-full text-sm font-semibold border ${COLORS[level] || COLORS.stable} ${className}`}>
      {level?.toUpperCase()}
    </span>
  );
}
