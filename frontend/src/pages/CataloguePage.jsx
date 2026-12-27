import { useEffect, useRef, useState } from 'react'
import { Edit3, Image as ImageIcon, Palette, Plus, Save, Upload, X } from 'lucide-react'
import Toast from '../components/Toast'
import { materialsApi } from '../services/api'
import { extractApiError, formatINR } from '../utils/constants'

const CATEGORIES = [
  'Exterior Paint',
  'Stone Cladding',
  'Exterior Tiles',
  'Texture Finish',
  'Glass Railing',
  'Metal Railing',
  'Decorative Exterior Panels',
]

const EMPTY_FORM = {
  material_name: '',
  category: 'Exterior Tiles',
  description: '',
  unit: 'tiles',
  coverage: 4,
  default_coats: 1,
  tile_width_ft: '',
  tile_height_ft: '',
  material_rate: 120,
  labour_rate: 35,
  labour_method: 'area',
  wastage_percentage: 10,
  appearance_mode: 'color', // 'color' | 'image' (mutually exclusive)
  color_hex: '#E6DCC8',
  imageFile: null,
  imagePreview: '',
}

function AppearanceToggle({ value, onChange, size = 'md' }) {
  const pad = size === 'sm' ? 'px-2.5 py-1 text-[11px]' : 'px-3 py-1.5 text-xs'
  return (
    <div
      role="radiogroup"
      aria-label="Material appearance type"
      className="inline-flex rounded-lg border border-slate-200 bg-slate-100 p-0.5"
    >
      <button
        type="button"
        role="radio"
        aria-checked={value === 'color'}
        onClick={() => onChange('color')}
        className={`inline-flex items-center gap-1.5 rounded-md font-semibold transition ${pad} ${
          value === 'color'
            ? 'bg-white text-brand-700 shadow-sm'
            : 'text-slate-600 hover:text-slate-900'
        }`}
      >
        <Palette className="h-3.5 w-3.5" />
        Color
      </button>
      <button
        type="button"
        role="radio"
        aria-checked={value === 'image'}
        onClick={() => onChange('image')}
        className={`inline-flex items-center gap-1.5 rounded-md font-semibold transition ${pad} ${
          value === 'image'
            ? 'bg-white text-brand-700 shadow-sm'
            : 'text-slate-600 hover:text-slate-900'
        }`}
      >
        <ImageIcon className="h-3.5 w-3.5" />
        Image
      </button>
    </div>
  )
}

export default function CataloguePage() {
  const [materials, setMaterials] = useState([])
  const [filter, setFilter] = useState('All')
  const [editing, setEditing] = useState(null)
  const [creating, setCreating] = useState(false)
  const [saving, setSaving] = useState(false)
  const [form, setForm] = useState(EMPTY_FORM)
  const [toast, setToast] = useState(null)
  const createFileRef = useRef(null)
  const editFileRef = useRef(null)

  const showToast = (message, type = 'success') => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 4000)
  }

  const revokeUrl = (url) => {
    if (url && url.startsWith('blob:')) URL.revokeObjectURL(url)
  }

  const load = async () => {
    try {
      setMaterials(await materialsApi.list())
    } catch (err) {
      showToast(extractApiError(err), 'error')
    }
  }

  useEffect(() => {
    load()
  }, [])

  const visible =
    filter === 'All' ? materials : materials.filter((m) => m.category === filter)

  const handleCreateModeChange = (mode) => {
    setForm((prev) => {
      if (mode === 'color') {
        revokeUrl(prev.imagePreview)
        if (createFileRef.current) createFileRef.current.value = ''
        return {
          ...prev,
          appearance_mode: 'color',
          color_hex: prev.color_hex || '#E6DCC8',
          imageFile: null,
          imagePreview: '',
        }
      }
      return {
        ...prev,
        appearance_mode: 'image',
        color_hex: '',
      }
    })
  }

  const handleCreateImageSelect = (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
      showToast('Please select a JPG, PNG, or WEBP image.', 'error')
      e.target.value = ''
      return
    }
    setForm((prev) => {
      revokeUrl(prev.imagePreview)
      return {
        ...prev,
        appearance_mode: 'image',
        color_hex: '',
        imageFile: file,
        imagePreview: URL.createObjectURL(file),
      }
    })
  }

  const clearCreateImage = () => {
    setForm((prev) => {
      revokeUrl(prev.imagePreview)
      if (createFileRef.current) createFileRef.current.value = ''
      return { ...prev, imageFile: null, imagePreview: '' }
    })
  }

  const startEdit = (m) => {
    const mode = m.appearance_mode === 'image' || !m.color_hex ? 'image' : 'color'
    setEditing({
      ...m,
      appearance_mode: mode,
      color_hex: mode === 'color' ? m.color_hex || '#E6DCC8' : '',
      imageFile: null,
      imagePreview: mode === 'image' ? m.texture_path || '' : '',
    })
  }

  const cancelEdit = () => {
    if (editing?.imagePreview) revokeUrl(editing.imagePreview)
    setEditing(null)
  }

  const handleEditModeChange = (mode) => {
    setEditing((prev) => {
      if (!prev) return prev
      if (mode === 'color') {
        revokeUrl(prev.imagePreview)
        if (editFileRef.current) editFileRef.current.value = ''
        return {
          ...prev,
          appearance_mode: 'color',
          color_hex: prev.color_hex || '#E6DCC8',
          imageFile: null,
          imagePreview: '',
        }
      }
      return {
        ...prev,
        appearance_mode: 'image',
        color_hex: '',
        imagePreview:
          prev.imageFile && prev.imagePreview
            ? prev.imagePreview
            : prev.texture_path && !prev.color_hex
            ? prev.texture_path
            : '',
      }
    })
  }

  const handleEditImageSelect = (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type)) {
      showToast('Please select a JPG, PNG, or WEBP image.', 'error')
      e.target.value = ''
      return
    }
    setEditing((prev) => {
      if (!prev) return prev
      revokeUrl(prev.imagePreview)
      return {
        ...prev,
        appearance_mode: 'image',
        color_hex: '',
        imageFile: file,
        imagePreview: URL.createObjectURL(file),
      }
    })
  }

  const handleSaveEdit = async () => {
    if (!editing) return
    if (editing.appearance_mode === 'image' && !editing.imageFile && !editing.imagePreview) {
      showToast('Please upload an image when Image mode is selected.', 'error')
      return
    }
    setSaving(true)
    try {
      const fd = new FormData()
      fd.append('appearance_mode', editing.appearance_mode)
      fd.append('material_rate', String(editing.material_rate))
      fd.append('labour_rate', String(editing.labour_rate))
      fd.append('coverage', String(editing.coverage))
      fd.append('wastage_percentage', String(editing.wastage_percentage))
      fd.append('is_sample_rate', 'false')

      if (editing.appearance_mode === 'color') {
        fd.append('color_hex', editing.color_hex || '#E6DCC8')
      } else if (editing.imageFile) {
        fd.append('image', editing.imageFile)
      }

      await materialsApi.updateWithMedia(editing.id, fd)
      revokeUrl(editing.imagePreview)
      setEditing(null)
      showToast('Material updated (existing project snapshots stay preserved).')
      load()
    } catch (err) {
      showToast(extractApiError(err), 'error')
    } finally {
      setSaving(false)
    }
  }

  const handleCreate = async (e) => {
    e.preventDefault()
    if (form.appearance_mode === 'image' && !form.imageFile) {
      showToast('Please upload a material image (or switch to Color).', 'error')
      return
    }
    if (form.appearance_mode === 'color' && !form.color_hex) {
      showToast('Please choose a swatch color (or switch to Image).', 'error')
      return
    }

    setSaving(true)
    try {
      const fd = new FormData()
      fd.append('material_name', form.material_name.trim())
      fd.append('category', form.category)
      if (form.description.trim()) fd.append('description', form.description.trim())
      fd.append('unit', form.unit.trim())
      fd.append('coverage', String(form.coverage))
      fd.append('default_coats', String(form.default_coats))
      if (form.tile_width_ft !== '') fd.append('tile_width_ft', String(form.tile_width_ft))
      if (form.tile_height_ft !== '') fd.append('tile_height_ft', String(form.tile_height_ft))
      fd.append('material_rate', String(form.material_rate))
      fd.append('labour_rate', String(form.labour_rate))
      fd.append('labour_method', form.labour_method)
      fd.append('wastage_percentage', String(form.wastage_percentage))
      fd.append('appearance_mode', form.appearance_mode)
      fd.append('is_sample_rate', 'false')

      if (form.appearance_mode === 'color') {
        fd.append('color_hex', form.color_hex)
      } else {
        fd.append('image', form.imageFile)
      }

      await materialsApi.createWithMedia(fd)
      revokeUrl(form.imagePreview)
      setForm(EMPTY_FORM)
      setCreating(false)
      showToast('New material added to catalogue.')
      load()
    } catch (err) {
      showToast(extractApiError(err), 'error')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Material Catalogue</h1>
          <p className="text-sm text-slate-500">
            Configurable exterior finishes with editable sample rates, coverage, and wastage percentages.
          </p>
        </div>
        <button onClick={() => setCreating((v) => !v)} className="btn-primary text-xs">
          <Plus className="h-4 w-4" />
          Add Custom Material
        </button>
      </div>

      {creating && (
        <form onSubmit={handleCreate} className="card p-5 grid grid-cols-1 gap-3 sm:grid-cols-3 lg:grid-cols-4">
          <div className="sm:col-span-2">
            <label className="label-text">Material Name *</label>
            <input
              required
              className="input-field"
              placeholder="e.g., Terracotta Cladding Tile"
              value={form.material_name}
              onChange={(e) => setForm({ ...form, material_name: e.target.value })}
            />
          </div>
          <div>
            <label className="label-text">Category</label>
            <select
              className="input-field"
              value={form.category}
              onChange={(e) => setForm({ ...form, category: e.target.value })}
            >
              {CATEGORIES.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="label-text">Unit</label>
            <input
              required
              className="input-field"
              value={form.unit}
              onChange={(e) => setForm({ ...form, unit: e.target.value })}
            />
          </div>
          <div>
            <label className="label-text">Material Rate (₹)</label>
            <input
              type="number"
              min="0"
              step="0.01"
              required
              className="input-field"
              value={form.material_rate}
              onChange={(e) => setForm({ ...form, material_rate: e.target.value })}
            />
          </div>
          <div>
            <label className="label-text">Labour Rate (₹)</label>
            <input
              type="number"
              min="0"
              step="0.01"
              required
              className="input-field"
              value={form.labour_rate}
              onChange={(e) => setForm({ ...form, labour_rate: e.target.value })}
            />
          </div>
          <div>
            <label className="label-text">Coverage (sq.ft/unit)</label>
            <input
              type="number"
              min="0.1"
              step="0.5"
              required
              className="input-field"
              value={form.coverage}
              onChange={(e) => setForm({ ...form, coverage: e.target.value })}
            />
          </div>
          <div>
            <label className="label-text">Wastage (%)</label>
            <input
              type="number"
              min="0"
              max="50"
              step="0.5"
              className="input-field"
              value={form.wastage_percentage}
              onChange={(e) => setForm({ ...form, wastage_percentage: e.target.value })}
            />
          </div>
          <div className="sm:col-span-3 lg:col-span-4 rounded-xl border border-slate-200 bg-slate-50/70 p-3.5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <div className="text-xs font-bold text-slate-800">
                  Material Appearance (choose one — not both) *
                </div>
                <div className="text-[11px] text-slate-500">
                  Pick either a solid swatch color or upload an actual tile / material image.
                </div>
              </div>
              <AppearanceToggle
                value={form.appearance_mode}
                onChange={handleCreateModeChange}
              />
            </div>

            {form.appearance_mode === 'color' ? (
              <div className="flex items-center gap-3">
                <input
                  type="color"
                  className="h-10 w-20 rounded-lg border border-slate-300 cursor-pointer bg-white"
                  value={form.color_hex || '#E6DCC8'}
                  onChange={(e) => setForm({ ...form, color_hex: e.target.value })}
                />
                <span className="rounded-md border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-mono font-semibold text-slate-700">
                  {(form.color_hex || '#E6DCC8').toUpperCase()}
                </span>
              </div>
            ) : (
              <div className="flex flex-wrap items-center gap-3">
                {form.imagePreview ? (
                  <div className="flex items-center gap-3 rounded-lg border border-slate-200 bg-white p-2">
                    <img
                      src={form.imagePreview}
                      alt="Selected material preview"
                      className="h-14 w-14 rounded-md border border-slate-200 object-cover"
                    />
                    <div className="min-w-0">
                      <div className="max-w-[200px] truncate text-xs font-semibold text-slate-800">
                        {form.imageFile?.name}
                      </div>
                      <button
                        type="button"
                        onClick={clearCreateImage}
                        className="mt-1 inline-flex items-center gap-1 text-[11px] font-semibold text-rose-600 hover:text-rose-700"
                      >
                        <X className="h-3 w-3" /> Remove
                      </button>
                    </div>
                  </div>
                ) : (
                  <label className="inline-flex cursor-pointer items-center gap-2 rounded-lg border border-dashed border-brand-400 bg-white px-4 py-2.5 text-xs font-semibold text-brand-700 hover:bg-brand-50 transition">
                    <Upload className="h-4 w-4" />
                    Upload Tile / Material Image (JPG, PNG, WEBP)
                    <input
                      ref={createFileRef}
                      type="file"
                      accept="image/jpeg,image/png,image/webp"
                      className="sr-only"
                      onChange={handleCreateImageSelect}
                    />
                  </label>
                )}
              </div>
            )}
          </div>
          <div className="sm:col-span-3 lg:col-span-4 flex justify-end gap-2">
            <button
              type="button"
              onClick={() => {
                revokeUrl(form.imagePreview)
                setForm(EMPTY_FORM)
                setCreating(false)
              }}
              className="btn-secondary text-xs"
            >
              Cancel
            </button>
            <button type="submit" disabled={saving} className="btn-accent text-xs">
              {saving ? 'Saving...' : 'Save Material'}
            </button>
          </div>
        </form>
      )}

      <div className="flex flex-wrap gap-1.5">
        {['All', ...CATEGORIES].map((cat) => (
          <button
            key={cat}
            onClick={() => setFilter(cat)}
            className={`rounded-full px-3 py-1.5 text-xs font-semibold transition ${
              filter === cat
                ? 'bg-brand-600 text-white'
                : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'
            }`}
          >
            {cat}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
        {visible.map((m) => (
          <div key={m.id} className="card p-4 flex flex-col gap-3">
            <div className="flex gap-3">
              <img
                src={m.texture_path}
                alt={m.material_name}
                className="h-16 w-16 rounded-lg border border-slate-200 object-cover shrink-0"
              />
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="text-[10px] font-bold uppercase tracking-wider text-brand-600">
                    {m.category}
                  </span>
                  {m.is_sample_rate && (
                    <span className="rounded bg-amber-50 px-1.5 py-0.5 text-[9px] font-semibold text-amber-800 border border-amber-200">
                      Sample
                    </span>
                  )}
                  {m.appearance_mode === 'image' || !m.color_hex ? (
                    <span className="inline-flex items-center gap-0.5 rounded bg-sky-50 px-1.5 py-0.5 text-[9px] font-semibold text-sky-700 border border-sky-200">
                      <ImageIcon className="h-2.5 w-2.5" /> Image
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 rounded bg-slate-50 px-1.5 py-0.5 text-[9px] font-semibold text-slate-600 border border-slate-200">
                      <span
                        className="h-2 w-2 rounded-full border border-slate-300"
                        style={{ backgroundColor: m.color_hex }}
                      />
                      Color
                    </span>
                  )}
                </div>
                <h3 className="text-sm font-bold text-slate-900">{m.material_name}</h3>
                <p className="mt-0.5 text-xs text-slate-500 line-clamp-2">{m.description}</p>
              </div>
            </div>

            {editing?.id === m.id ? (
              <div className="grid grid-cols-2 gap-2 rounded-lg bg-slate-50 p-3 border border-slate-200">
                <div>
                  <label className="text-[10px] font-semibold text-slate-600">Mat. Rate (₹)</label>
                  <input
                    type="number"
                    className="input-field !py-1 text-xs"
                    value={editing.material_rate}
                    onChange={(e) => setEditing({ ...editing, material_rate: e.target.value })}
                  />
                </div>
                <div>
                  <label className="text-[10px] font-semibold text-slate-600">Lab. Rate (₹)</label>
                  <input
                    type="number"
                    className="input-field !py-1 text-xs"
                    value={editing.labour_rate}
                    onChange={(e) => setEditing({ ...editing, labour_rate: e.target.value })}
                  />
                </div>
                <div>
                  <label className="text-[10px] font-semibold text-slate-600">Coverage</label>
                  <input
                    type="number"
                    step="0.5"
                    className="input-field !py-1 text-xs"
                    value={editing.coverage}
                    onChange={(e) => setEditing({ ...editing, coverage: e.target.value })}
                  />
                </div>
                <div>
                  <label className="text-[10px] font-semibold text-slate-600">Wastage %</label>
                  <input
                    type="number"
                    className="input-field !py-1 text-xs"
                    value={editing.wastage_percentage}
                    onChange={(e) => setEditing({ ...editing, wastage_percentage: e.target.value })}
                  />
                </div>
                <div className="col-span-2 space-y-2 border-t border-slate-200 pt-2">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[10px] font-semibold text-slate-600">
                      Color or Image (one only)
                    </span>
                    <AppearanceToggle
                      size="sm"
                      value={editing.appearance_mode}
                      onChange={handleEditModeChange}
                    />
                  </div>
                  {editing.appearance_mode === 'color' ? (
                    <div className="flex items-center gap-2">
                      <input
                        type="color"
                        className="h-8 w-14 rounded border border-slate-300 cursor-pointer bg-white"
                        value={editing.color_hex || '#E6DCC8'}
                        onChange={(e) => setEditing({ ...editing, color_hex: e.target.value })}
                      />
                      <span className="text-[11px] font-mono text-slate-600">
                        {(editing.color_hex || '#E6DCC8').toUpperCase()}
                      </span>
                    </div>
                  ) : (
                    <div className="flex items-center gap-2">
                      {editing.imagePreview && (
                        <img
                          src={editing.imagePreview}
                          alt="Material preview"
                          className="h-9 w-9 rounded border border-slate-200 object-cover shrink-0"
                        />
                      )}
                      <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-dashed border-brand-400 bg-white px-2.5 py-1.5 text-[11px] font-semibold text-brand-700 hover:bg-brand-50">
                        <Upload className="h-3 w-3" />
                        {editing.imagePreview ? 'Replace Image' : 'Upload Image'}
                        <input
                          ref={editFileRef}
                          type="file"
                          accept="image/jpeg,image/png,image/webp"
                          className="sr-only"
                          onChange={handleEditImageSelect}
                        />
                      </label>
                    </div>
                  )}
                </div>
                <div className="col-span-2 flex justify-end gap-2 pt-1">
                  <button onClick={cancelEdit} className="btn-secondary !py-1 !px-2 text-xs">
                    <X className="h-3.5 w-3.5" /> Cancel
                  </button>
                  <button onClick={handleSaveEdit} disabled={saving} className="btn-primary !py-1 !px-2 text-xs">
                    <Save className="h-3.5 w-3.5" /> Save
                  </button>
                </div>
              </div>
            ) : (
              <div className="mt-auto flex items-center justify-between border-t border-slate-100 pt-3 text-xs">
                <div>
                  <div className="font-bold text-slate-900">
                    {formatINR(m.material_rate)} / {m.unit}
                  </div>
                  <div className="text-[11px] text-slate-500">
                    Labour: {formatINR(m.labour_rate)} • Wastage: {m.wastage_percentage}%
                  </div>
                </div>
                <button onClick={() => startEdit(m)} className="btn-secondary !py-1.5 !px-2.5 text-xs">
                  <Edit3 className="h-3.5 w-3.5" /> Edit
                </button>
              </div>
            )}
          </div>
        ))}
      </div>

      <Toast message={toast?.message} type={toast?.type} onClose={() => setToast(null)} />
    </div>
  )
}
