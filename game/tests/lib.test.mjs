import assert from "node:assert/strict";
import { test } from "node:test";

import {
  applyLocalCalibrations, buildRound, filterLiveResults, normalize, offsetFromTaps, randomSong, searchSongs,
} from "../js/lib.js";

const index = () => ({
  songs: [
    { id: 1, artist: "Nirvana", title: "Lithium", categories: ["grunge"], hasLyrics: true,
      videos: [{ videoId: "a", channelId: "C1", offsetMs: null }, { videoId: "b", channelId: "C2", offsetMs: 300 }] },
    { id: 2, artist: "Beyoncé", title: "Halo", categories: ["divas-2000s"], hasLyrics: false,
      videos: [{ videoId: "c", channelId: "C1", offsetMs: null }] },
    { id: 3, artist: "Pearl Jam", title: "Black", categories: ["grunge"], hasLyrics: true,
      videos: [{ videoId: "d", channelId: "C1", offsetMs: null }] },
  ],
});

test("normalize matches the Python catalog", () => {
  assert.equal(normalize("Beyoncé feat. Jay-Z"), "beyonce");
  assert.equal(normalize("  Don't  Stop!  "), "don t stop");
  assert.equal(normalize("Coração Feat. Alguém"), "coracao");
});

test("search ignores accents and requires every word", () => {
  assert.deepEqual(searchSongs(index(), "beyonce").map((s) => s.id), [2]);
  assert.deepEqual(searchSongs(index(), "pearl black").map((s) => s.id), [3]);
  assert.deepEqual(searchSongs(index(), "pearl halo"), []);
});

test("search filters by category and lyrics", () => {
  assert.deepEqual(searchSongs(index(), "", { category: "grunge" }).map((s) => s.id).sort(), [1, 3]);
  assert.deepEqual(searchSongs(index(), "", { onlyWithLyrics: true }).map((s) => s.id).sort(), [1, 3]);
});

test("exact title match ranks first", () => {
  const idx = index();
  idx.songs.push({ id: 4, artist: "Black Sabbath", title: "Paranoid", categories: [], hasLyrics: true, videos: [{}] });
  assert.equal(searchSongs(idx, "black")[0].id, 3);
});

test("local calibrations override and move calibrated video first", () => {
  const idx = applyLocalCalibrations(index(), { a: -120, d: 0 });
  assert.deepEqual(idx.songs[0].videos.map((v) => [v.videoId, v.offsetMs]), [["a", -120], ["b", 300]]);
  assert.equal(idx.songs[2].videos[0].offsetMs, 0);
});

test("buildRound applies offset and keeps order", () => {
  const lines = Array.from({ length: 10 }, (_, i) => [i * 4000, `verso ${i}`]);
  const r = buildRound(lines, 1500, { rng: () => 0 });
  assert.deepEqual(r.leadIn, ["verso 0", "verso 1", "verso 2", "verso 3"]);
  assert.deepEqual(r.answer, ["verso 4", "verso 5"]);
  assert.equal(r.startSeconds, 1.5);
  assert.equal(r.stopSeconds, 17.5);
  assert.equal(r.answerEndSeconds, 25.5);
  assert.equal(buildRound(lines.slice(0, 6)), null);
});

test("offsetFromTaps uses the median", () => {
  const taps = [
    { lineMs: 10000, videoSeconds: 11.2 },
    { lineMs: 20000, videoSeconds: 21.25 },
    { lineMs: 30000, videoSeconds: 33.0 }, // marcação atrasada
  ];
  assert.equal(offsetFromTaps(taps), 1250);
  assert.equal(offsetFromTaps([]), null);
});

test("randomSong picks only songs with lyrics in the category", () => {
  assert.equal(randomSong(index(), { category: "divas-2000s" }), null);
  assert.equal(randomSong(index(), { category: "grunge", rng: () => 0.99 }).id, 3);
});

test("live results are restricted to curated channels", () => {
  const items = [
    { id: { videoId: "x" }, snippet: { channelId: "C1", title: "Halo &amp; more", channelTitle: "K" } },
    { id: { videoId: "y" }, snippet: { channelId: "OTHER", title: "Halo", channelTitle: "Z" } },
    { id: { channelId: "C1" }, snippet: { channelId: "C1", title: "canal" } },
  ];
  assert.deepEqual(filterLiveResults(items, ["C1"]), [
    { videoId: "x", channelId: "C1", title: "Halo & more", channelTitle: "K" },
  ]);
});
