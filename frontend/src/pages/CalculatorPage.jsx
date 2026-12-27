import { useState } from 'react'
import { Calculator } from 'lucide-react'
import { estimationApi } from '../services/api'
import { extractApiError, formatINR } from '../utils/constants'

export default function CalculatorPage() {
  const [form, setForm] = useState({
    category: 'Exterior Paint',
    material_name: 'Exterior Paint',
    area_sqft: 500,
    length_ft: 25,
    coverage: 100,
    coats: 2,
    wastage_percentage: 10,
    tile_width_ft: 2,
    tile_height_ft: 2,
    material_rate: 350,
    labour_rate: 20,
    labour_method: 'area',
    unit: 'litres',
  })
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  const handleCalculate = async (e) => {
    e.preventDefault()
    setError(null)
    try {
      const payload = {
        ...form,
        area_sqft: Number(form.area_sqft),
        length_ft: Number(form.length_ft),
        coverage: Number(form.coverage),
        coats: Number(form.coats),
        wastage_percentage: Number(form.wastage_percentage),
        tile_width_ft: Number(form.tile_width_ft),
        tile_height_ft: Number(form.tile_height_ft),
        material_rate: Number(form.material_rate),
        labour_rate: Number(form.labour_rate),
      }
      setResult(await estimationApi.standaloneCalculate(payload))
    } catch (err) {
      setError(extractApiError(err))
    }
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Quick Material &amp; Cost Calculator</h1>
        <p className="text-sm text-slate-500">
          Directly powered by the backend calculation service (<code>POST /api/estimation/calculate</code>).
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
        <form onSubmit={handleCalculate} className="card p-5 space-y-3">
          <div>
            <label className="label-text">Category</label>
            <select
              className="input-field"
              value={form.category}
              onChange={(e) => {
                const cat = e.target.value
                setForm((f) => ({
                  ...f,
                  category: cat,
                  unit:
                    cat === 'Exterior Paint'
                      ? 'litres'
                      : cat === 'Exterior Tiles'
                      ? 'tiles'
                      : cat.includes('Railing')
                      ? 'running ft'
                      : 'sq.ft',
                  coverage: cat === 'Exterior Paint' ? 100 : cat === 'Exterior Tiles' ? 4 : 1,
                  labour_method: cat.includes('Railing') ? 'quantity' : 'area',
                }))
              }}
            >
              <option>Exterior Paint</option>
              <option>Exterior Tiles</option>
              <option>Stone Cladding</option>
              <option>Texture Finish</option>
              <option>Glass Railing</option>
              <option>Metal Railing</option>
              <option>Decorative Exterior Panels</option>
            </select>
          </div>

          <div className="grid grid-cols-2 gap-3">
            {form.category.includes('Railing') ? (
              <div className="col-span-2">
                <label className="label-text">Railing Length (running ft)</label>
                <input
                  type="number"
                  className="input-field"
                  value={form.length_ft}
                  onChange={(e) => setForm({ ...form, length_ft: e.target.value })}
                />
              </div>
            ) : (
              <div>
                <label className="label-text">Net Area (sq.ft)</label>
                <input
                  type="number"
                  className="input-field"
                  value={form.area_sqft}
                  onChange={(e) => setForm({ ...form, area_sqft: e.target.value })}
                />
              </div>
            )}

            {form.category === 'Exterior Paint' && (
              <div>
                <label className="label-text">Coats</label>
                <input
                  type="number"
                  min={1}
                  max={5}
                  className="input-field"
                  value={form.coats}
                  onChange={(e) => setForm({ ...form, coats: e.target.value })}
                />
              </div>
            )}

            {form.category === 'Exterior Tiles' && (
              <>
                <div>
                  <label className="label-text">Tile Width (ft)</label>
                  <input
                    type="number"
                    step="0.1"
                    className="input-field"
                    value={form.tile_width_ft}
                    onChange={(e) => setForm({ ...form, tile_width_ft: e.target.value })}
                  />
                </div>
                <div>
                  <label className="label-text">Tile Height (ft)</label>
                  <input
                    type="number"
                    step="0.1"
                    className="input-field"
                    value={form.tile_height_ft}
                    onChange={(e) => setForm({ ...form, tile_height_ft: e.target.value })}
                  />
                </div>
              </>
            )}

            <div>
              <label className="label-text">Coverage (sq.ft/unit)</label>
              <input
                type="number"
                step="0.5"
                className="input-field"
                value={form.coverage}
                onChange={(e) => setForm({ ...form, coverage: e.target.value })}
              />
            </div>

            <div>
              <label className="label-text">Wastage %</label>
              <input
                type="number"
                className="input-field"
                value={form.wastage_percentage}
                onChange={(e) => setForm({ ...form, wastage_percentage: e.target.value })}
              />
            </div>

            <div>
              <label className="label-text">Material Rate (₹)</label>
              <input
                type="number"
                className="input-field"
                value={form.material_rate}
                onChange={(e) => setForm({ ...form, material_rate: e.target.value })}
              />
            </div>

            <div>
              <label className="label-text">Labour Rate (₹)</label>
              <input
                type="number"
                className="input-field"
                value={form.labour_rate}
                onChange={(e) => setForm({ ...form, labour_rate: e.target.value })}
              />
            </div>
          </div>

          {error && <div className="text-xs text-rose-600">{error}</div>}
          <button type="submit" className="btn-primary w-full">
            <Calculator className="h-4 w-4" />
            Calculate Quantity &amp; Cost
          </button>
        </form>

        <div className="card p-5 flex flex-col justify-center">
          {!result ? (
            <div className="text-center text-sm text-slate-400">
              Enter dimensions and rates, then press <strong>Calculate</strong> to see exact backend output.
            </div>
          ) : (
            <div className="space-y-4">
              <div className="rounded-xl bg-brand-600 p-4 text-white">
                <div className="text-xs text-brand-100 uppercase font-semibold">Estimated Total</div>
                <div className="text-3xl font-extrabold mt-1">{formatINR(result.total_cost)}</div>
              </div>
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="rounded-lg bg-slate-50 p-3 border border-slate-200">
                  <div className="text-slate-500">Base Quantity</div>
                  <div className="text-sm font-bold text-slate-900">
                    {result.base_quantity} {result.unit}
                  </div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3 border border-slate-200">
                  <div className="text-slate-500">Wastage Quantity</div>
                  <div className="text-sm font-bold text-amber-700">
                    +{result.wastage_quantity} {result.unit}
                  </div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3 border border-slate-200">
                  <div className="text-slate-500">Final Required Qty</div>
                  <div className="text-sm font-bold text-brand-700">
                    {result.required_quantity} {result.unit}
                  </div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3 border border-slate-200">
                  <div className="text-slate-500">Material Cost</div>
                  <div className="text-sm font-bold text-slate-900">{formatINR(result.material_cost)}</div>
                </div>
                <div className="col-span-2 rounded-lg bg-slate-50 p-3 border border-slate-200">
                  <div className="text-slate-500">Labour Cost ({result.labour_method}-based)</div>
                  <div className="text-sm font-bold text-slate-900">{formatINR(result.labour_cost)}</div>
                </div>
              </div>
              <div className="rounded-lg bg-slate-100 p-2.5 text-[11px] font-mono text-slate-700">
                Formula: {result.formula}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
