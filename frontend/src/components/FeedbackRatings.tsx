import { Star } from "lucide-react";

export function FeedbackRatings({
  label,
  value,
  onChange,
}: {
  label: string;
  value: number;
  onChange: (value: number) => void;
}) {
  return (
    <fieldset>
      <legend className="text-sm font-bold text-slate-700">{label}</legend>
      <div className="mt-2 flex gap-1" role="radiogroup" aria-label={label}>
        {[1, 2, 3, 4, 5].map((rating) => (
          <button
            key={rating}
            type="button"
            role="radio"
            aria-checked={value === rating}
            aria-label={`${rating} out of 5`}
            onClick={() => onChange(rating)}
            className={`grid size-11 place-items-center rounded-lg transition-colors focus-visible:outline-none focus-visible:ring-4 focus-visible:ring-indigo-100 ${
              rating <= value ? "text-amber-500" : "text-slate-300 hover:text-amber-400"
            }`}
          >
            <Star className="size-6" fill={rating <= value ? "currentColor" : "none"} aria-hidden="true" />
          </button>
        ))}
      </div>
    </fieldset>
  );
}
