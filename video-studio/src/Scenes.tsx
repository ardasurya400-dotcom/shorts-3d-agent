import { C, cue, Pill } from './lib';
import { StatPop, TargetRing, CalloutTag, FactBadge, FlowArrow } from './MotionHud';

export function Scene0() {
  return (
    <>
      <Pill text="USIA REKOR" x={540} y={270} fill={C.yellow} at={cue(0, 0)} fs={46} />
      <StatPop target={18} suffix=" TAHUN" label="USIA PROFESOR" x={300} y={1060} at={cue(0, 2)} color={C.yellow} />
      <TargetRing x={720} y={340} r={70} at={cue(1, 0)} color={C.teal} />
      <CalloutTag text="PROFESOR TERMUDA" tx={720} ty={340} lx={340} ly={460} at={cue(1, 9)} />
    </>
  );
}

export function Scene1() {
  return (
    <>
      <Pill text="REKOR DUNIA" x={540} y={270} fill={C.teal} at={cue(2, 0)} fs={46} />
      <TargetRing x={300} y={260} r={65} at={cue(2, 4)} color={C.orange} />
      <CalloutTag text="NATHAN THOMAS" tx={500} ty={320} lx={220} ly={440} at={cue(2, 1)} />
      <FactBadge title="PEMUDA GENIUS" subtitle="Memecahkan rekor dunia profesor termuda" x={540} y={1100} at={cue(3, 1)} fromLeft={true} accent={C.teal} />
    </>
  );
}

export function Scene2() {
  return (
    <>
      <Pill text="RAHASIA OTAK" x={540} y={270} fill={C.yellow} at={cue(4, 0)} fs={46} />
      <TargetRing x={500} y={480} r={80} at={cue(4, 6)} color={C.yellow} />
      <FlowArrow x1={220} y1={920} x2={500} y2={600} at={cue(5, 2)} color={C.teal} />
      <StatPop target={100} suffix="%" label="MASA NEUROPLASTISITAS" x={540} y={1080} at={cue(5, 8)} color={C.orange} />
    </>
  );
}

export function Scene3() {
  return (
    <>
      <Pill text="KONEKSI SARAF" x={540} y={270} fill={C.coral} at={cue(6, 0)} fs={46} />
      <TargetRing x={520} y={450} r={90} at={cue(6, 6)} color={C.coral} />
      <CalloutTag text="REAKSI CEPAT" tx={520} ty={450} lx={240} ly={380} at={cue(7, 4)} />
      <FactBadge title="KONEKSI SARAF" subtitle="Menyerap informasi secepat spons air" x={540} y={1100} at={cue(6, 0)} fromLeft={false} accent={C.yellow} />
    </>
  );
}

export function Scene4() {
  return (
    <>
      <Pill text="MASA EMAS" x={540} y={270} fill={C.teal} at={cue(8, 0)} fs={46} />
      <TargetRing x={660} y={460} r={75} at={cue(8, 6)} color={C.yellow} />
      <StatPop target={24} suffix=" JAM" label="LATIHAN KONSISTEN" x={280} y={480} at={cue(8, 10)} color={C.orange} />
      <FactBadge title="FOKUS MENDALAM" subtitle="Melatih otak dengan masalah kompleks setiap hari" x={540} y={1080} at={cue(9, 6)} fromLeft={true} accent={C.teal} />
    </>
  );
}

export function Scene5() {
  return (
    <>
      <Pill text="POTENSI KITA" x={540} y={270} fill={C.yellow} at={cue(10, 0)} fs={46} />
      <TargetRing x={480} y={420} r={80} at={cue(10, 5)} color={C.teal} />
      <CalloutTag text="ASAH POTENSI" tx={480} ty={420} lx={220} ly={550} at={cue(10, 12)} />
      <FactBadge title="KONSISTENSI" subtitle="Kembangkan potensi besar kalian mulai hari ini" x={540} y={1100} at={cue(11, 7)} fromLeft={false} accent={C.yellow} />
    </>
  );
}
