import patchUrl from "@/assets/unit-patch.svg";

/**
 * The unit patch: an embroidered-patch parody drawn in SVG by
 * scripts/build-unit-patch.mjs. Loaded as an <img> so it stays a static,
 * cacheable file that opens full size on its own.
 */
export function UnitPatch() {
  return (
    <figure className="ajh-patch">
      <a href={patchUrl} target="_blank" rel="noopener" className="ajh-patch__link">
        <img
          src={patchUrl}
          width={640}
          height={640}
          loading="lazy"
          decoding="async"
          alt="Embroidered unit patch reading Volatility Intelligence Unit, ESNUPI, Financial Engineering: a hound in a reaper's cloak holding an hourglass, with Monte Carlo paths fanning across a sunset sky."
        />
      </a>
      <figcaption className="ajh-cap">
        Unit patch, Volatility Intelligence Unit. Drawn in SVG: the scythe blade is half a bell curve out to
        three sigma, the beads stack as Binomial(8, ½), and the paths are seeded Brownian bridges.
      </figcaption>
    </figure>
  );
}
