export default function UnavailableCard({ name }: { name: string }) {
  return (
    <article
      aria-label={`${name} weather unavailable`}
      className="max-w-md mx-auto bg-white rounded-xl shadow-lg overflow-hidden w-full"
    >
      <header className="bg-gradient-to-r from-gray-400 to-gray-500 px-6 py-4">
        <h2 className="text-2xl font-bold text-white">{name}</h2>
      </header>
      <p className="p-6 text-gray-600">Weather data is currently unavailable.</p>
    </article>
  );
}
