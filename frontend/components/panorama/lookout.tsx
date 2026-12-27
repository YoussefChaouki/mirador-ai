/** The lookout tower, base at (0, 0), 100 units tall. Also the logo. */
export function LookoutShape() {
  return (
    <>
      <path d="M-27 -74L0 -100L27 -74Z" />
      <path d="M-20 -72H20V-50H26V-44H-26V-50H-20ZM-14 -66V-53H-3V-66ZM3 -66V-53H14V-66Z" fillRule="evenodd" />
      <path
        d="M-17 -44L-25 0M17 -44L25 0M-18.5 -36L22 -17M18.5 -36L-22 -17M-22 -17L25 0M22 -17L-25 0"
        fill="none"
        stroke="currentColor"
        strokeWidth="4.5"
      />
    </>
  );
}
