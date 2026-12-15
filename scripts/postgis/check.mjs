import { strict as assert } from 'node:assert'
import { readFileSync } from 'node:fs'
import { PGlite } from '@electric-sql/pglite'
import { postgis } from '@electric-sql/pglite-postgis'

const root = new URL('../../', import.meta.url)
const sql = readFileSync(new URL('load.sql', root), 'utf8')
  .replace(/^\\set ON_ERROR_STOP on\r?\n/, '')
const pg = new PGlite({ extensions: { postgis } })

try {
  await pg.waitReady
  // Reproduce the Compose mount inside the disposable WASM filesystem.
  const files = pg.Module.FS
  files.mkdir('/extracts')
  const areas = ['Velachery', 'Madipakkam', 'Pallikaranai']
  const expected = []
  for (const area of areas) {
    const raw = readFileSync(new URL('data/' + area + '.geojson', root))
    files.writeFile('/extracts/' + area + '.geojson', raw)
    const { features } = JSON.parse(raw)
    assert.ok(features.length > 0, area + ' has no features')
    for (const { id, properties } of features) {
      assert.equal(properties.area, area)
      expected.push([area, id, properties.kind, Date.parse(properties.snapshot)])
    }
  }

  const byKey = (a, b) => JSON.stringify(a).localeCompare(JSON.stringify(b))
  expected.sort(byKey)
  for (let pass = 1; pass <= 2; pass++) {
    for (const area of areas) {
      // Only fixed pilot names above are substituted for the psql variable.
      await pg.exec(sql.replaceAll(":'area'", "'" + area + "'"))
    }
    const { rows } = await pg.query(`
      SELECT area, id, kind, snapshot,
             ST_IsValid(geom) AND ST_SRID(geom)=4326 AND ST_Length(geom)>0 AS valid
      FROM segment`)
    assert.equal(rows.length, expected.length)
    const actual = rows.map(({ area, id, kind, snapshot, valid }) => {
      assert.ok(valid, 'Invalid geometry for ' + id)
      return [area, id, kind, snapshot.getTime()]
    }).sort(byKey)
    expected.forEach((item, index) => assert.deepEqual(actual[index], item))
    console.log('Pass', pass, 'verified', rows.length, 'segments across all three pilots')
  }
} finally {
  await pg.close()
}
