<!-- The signature: a weather front under the header. Cold triangles on the left (what we observed),
     warm half-discs on the right (what we forecast). Decorative; the label says what it means. -->
<div class="front" role="img" aria-label="Weather front: observed data on the left, forecasts on the right"></div>

<style>
  .front {
    height: 12px; position: relative;
    background:
      linear-gradient(var(--cold), var(--cold)) 0 100% / 50% 2px no-repeat,
      linear-gradient(var(--warm), var(--warm)) 100% 100% / 50% 2px no-repeat;
  }
  .front::before, .front::after { content: ""; position: absolute; bottom: 2px; height: 9px; width: 50%; }
  .front::before { left: 0; background: conic-gradient(from 150deg at 50% 0, transparent 0 0, var(--cold) 0 60deg, transparent 60deg) 0 0 / 22px 9px repeat-x; }
  .front::after { right: 0; background: radial-gradient(circle at 50% 100%, var(--warm) 0 5px, transparent 5.5px) 0 0 / 22px 9px repeat-x; }
</style>
