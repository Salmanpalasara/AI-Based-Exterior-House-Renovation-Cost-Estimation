import { useCallback, useEffect, useState } from 'react'
import { useDropzone } from 'react-dropzone'
import { useNavigate, useParams } from 'react-router-dom'
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Image as ImageIcon,
  Loader2,
  Sparkles,
  Trash2,
  UploadCloud,
} from 'lucide-react'
import ProjectStepper from '../components/ProjectStepper'
import Toast from '../components/Toast'
import { projectsApi, systemApi } from '../services/api'
import { extractApiError } from '../utils/constants'

export default function CreateProjectPage() {
  const { projectId } = useParams()
  const navigate = useNavigate()

  const [projectName, setProjectName] = useState('')
  const [description, setDescription] = useState('')
  const [selectedFile, setSelectedFile] = useState(null)
  const [previewUrl, setPreviewUrl] = useState(null)
  const [project, setProject] = useState(null)
  const [validation, setValidation] = useState(null)
  const [samples, setSamples] = useState([])
  const [uploading, setUploading] = useState(false)
  const [errorBox, setErrorBox] = useState(null)
  const [toast, setToast] = useState(null)

  const showToast = (message, type = 'success') => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 4000)
  }

  useEffect(() => {
    systemApi.sampleImages().then(setSamples).catch(() => {})
    if (projectId) {
      projectsApi
        .get(projectId)
        .then((data) => {
          setProject(data)
          setProjectName(data.project_name || '')
          setDescription(data.description || '')
          setValidation(data.image_quality || null)
          if (data.original_image_path) {
            setPreviewUrl(data.original_image_path)
          }
        })
        .catch((err) => showToast(extractApiError(err), 'error'))
    }
  }, [projectId])

  const onDrop = useCallback((acceptedFiles) => {
    setErrorBox(null)
    if (!acceptedFiles?.length) return
    const file = acceptedFiles[0]
    setSelectedFile(file)
    setValidation(null)
    setPreviewUrl(URL.createObjectURL(file))
  }, [])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    multiple: false,
    accept: { 'image/jpeg': ['.jpg', '.jpeg'], 'image/png': ['.png'] },
  })

  const handleUpload = async () => {
    setErrorBox(null)
    if (!projectName.trim()) {
      setErrorBox('Please enter a project name before uploading.')
      return
    }
    if (!selectedFile && project?.original_image_path) {
      // Save name/description changes and continue
      try {
        await projectsApi.update(project.id, {
          project_name: projectName.trim(),
          description: description.trim() || null,
        })
        navigate(`/projects/${project.id}/regions`)
      } catch (err) {
        setErrorBox(extractApiError(err))
      }
      return
    }
    if (!selectedFile) {
      setErrorBox('Please select or drop a JPG, JPEG, or PNG photograph of your house exterior.')
      return
    }

    setUploading(true)
    try {
      const formData = new FormData()
      formData.append('file', selectedFile)
      formData.append('project_name', projectName.trim())
      if (description.trim()) formData.append('description', description.trim())
      if (project?.id) formData.append('project_id', String(project.id))

      const res = await projectsApi.uploadImage(formData)
      setProject(res.project)
      setValidation(res.validation)
      setPreviewUrl(res.project.original_image_path)
      setSelectedFile(null)
      showToast('Image uploaded and validated successfully!')
    } catch (err) {
      const detail = err?.response?.data?.detail
      if (detail && detail.errors) {
        setValidation(detail)
        setErrorBox(detail.errors.join(' '))
      } else {
        setErrorBox(extractApiError(err))
      }
    } finally {
      setUploading(false)
    }
  }

  const handleUseSample = async (filename) => {
    setErrorBox(null)
    const nameToUse = projectName.trim() || 'Sample Modern House Renovation'
    setUploading(true)
    try {
      let pid = project?.id
      if (!pid) {
        const created = await projectsApi.create({
          project_name: nameToUse,
          description: description.trim() || 'Built-in sample exterior house demonstration project',
        })
        pid = created.id
        setProjectName(created.project_name)
      }
      const res = await projectsApi.useSampleImage(pid, filename)
      setProject(res.project)
      setValidation(res.validation)
      setPreviewUrl(res.project.original_image_path)
      setSelectedFile(null)
      showToast('Sample house exterior photograph loaded and validated!')
    } catch (err) {
      setErrorBox(extractApiError(err))
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="space-y-6">
      {project && (
        <ProjectStepper
          projectId={project.id}
          projectName={project.project_name}
          currentStep="upload"
          completed={{
            upload: Boolean(project.original_image_path),
            regions: (project.regions?.length || project.region_count || 0) > 0,
            materials: (project.assignments?.length || 0) > 0,
            preview: Boolean(project.redesigned_image_path),
            estimate: Boolean(project.latest_grand_total || Object.keys(project.latest_estimates || {}).length),
          }}
        />
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Left: Form + Dropzone */}
        <div className="space-y-5 lg:col-span-2">
          <div className="card p-6">
            <h2 className="text-xl font-bold text-slate-900">
              {project ? 'Project Details & Exterior Photograph' : 'Create New Renovation Project'}
            </h2>
            <p className="mt-1 text-sm text-slate-500">
              Upload a clear, straight-on daylight photograph of the front or exterior of your house
              so walls, windows, balcony, pillars, and parapet edges are easy to identify.
            </p>

            <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="sm:col-span-2">
                <label className="label-text">Project Name *</label>
                <input
                  type="text"
                  value={projectName}
                  onChange={(e) => setProjectName(e.target.value)}
                  placeholder="e.g., Greenview Villa Front Facade Renovation"
                  className="input-field"
                />
              </div>
              <div className="sm:col-span-2">
                <label className="label-text">Notes / Description (Optional)</label>
                <textarea
                  rows={2}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="e.g., Planning repaint + stone cladding on balcony before monsoon"
                  className="input-field"
                />
              </div>
            </div>

            {/* Dropzone */}
            <div className="mt-5">
              <label className="label-text">House Exterior Photograph (JPG, JPEG, PNG — Max 15 MB)</label>
              <div
                {...getRootProps()}
                className={`mt-1 flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-8 text-center transition ${
                  isDragActive
                    ? 'border-brand-500 bg-brand-50'
                    : 'border-slate-300 bg-slate-50 hover:border-brand-400 hover:bg-slate-100/70'
                }`}
              >
                <input {...getInputProps()} />
                <UploadCloud className="h-10 w-10 text-brand-500" />
                <p className="mt-2 text-sm font-semibold text-slate-800">
                  {isDragActive ? 'Drop your photo here' : 'Drag & drop a house photo, or click to browse'}
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  Recommended: daylight front elevation, at least 800 × 550 px
                </p>
              </div>
            </div>

            {/* Built-in Sample Photo for quick demo */}
            {samples.length > 0 && (
              <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-amber-200 bg-amber-50 p-3">
                <div className="flex items-center gap-2 text-xs text-amber-900">
                  <Sparkles className="h-4 w-4 text-amber-600 shrink-0" />
                  <span>
                    <strong>Quick Demo:</strong> Don&apos;t have a house photo handy? Load our built-in sample front-elevation photograph.
                  </span>
                </div>
                {samples.map((s) => (
                  <button
                    key={s.filename}
                    onClick={() => handleUseSample(s.filename)}
                    disabled={uploading}
                    className="btn-secondary !py-1.5 !px-3 text-xs border-amber-300 text-amber-900 hover:bg-amber-100"
                  >
                    Use Sample Photo
                  </button>
                ))}
              </div>
            )}

            {errorBox && (
              <div className="mt-4 flex items-start gap-2 rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
                <span>{errorBox}</span>
              </div>
            )}

            <div className="mt-6 flex flex-wrap items-center gap-3">
              <button
                onClick={handleUpload}
                disabled={uploading}
                className="btn-primary"
              >
                {uploading && <Loader2 className="h-4 w-4 animate-spin" />}
                {selectedFile
                  ? 'Upload & Validate Image'
                  : project?.original_image_path
                  ? 'Save & Continue to Regions'
                  : 'Upload & Validate Image'}
              </button>

              {project?.original_image_path && validation?.valid && (
                <button
                  onClick={() => navigate(`/projects/${project.id}/regions`)}
                  className="btn-accent"
                >
                  Continue to Region Selection
                  <ArrowRight className="h-4 w-4" />
                </button>
              )}
            </div>
          </div>
        </div>

        {/* Right: Preview + Validation Report */}
        <div className="space-y-5">
          <div className="card p-4">
            <div className="mb-2 flex items-center justify-between">
              <h3 className="text-sm font-bold text-slate-900">Image Preview</h3>
              {previewUrl && (
                <button
                  onClick={() => {
                    setSelectedFile(null)
                    setPreviewUrl(null)
                    setValidation(null)
                  }}
                  className="inline-flex items-center gap-1 text-xs font-medium text-rose-600 hover:underline"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  Replace
                </button>
              )}
            </div>
            {previewUrl ? (
              <img
                src={previewUrl}
                alt="House preview"
                className="w-full rounded-lg border border-slate-200 object-cover max-h-64"
              />
            ) : (
              <div className="flex h-48 flex-col items-center justify-center rounded-lg border border-dashed border-slate-200 bg-slate-50 text-slate-400">
                <ImageIcon className="h-8 w-8" />
                <span className="mt-1 text-xs">Preview appears here</span>
              </div>
            )}
          </div>

          {validation && (
            <div
              className={`card p-4 border ${
                validation.valid ? 'border-emerald-200 bg-emerald-50/40' : 'border-rose-200 bg-rose-50/40'
              }`}
            >
              <div className="flex items-center gap-2">
                {validation.valid ? (
                  <CheckCircle2 className="h-5 w-5 text-emerald-600" />
                ) : (
                  <AlertTriangle className="h-5 w-5 text-rose-600" />
                )}
                <h3 className="text-sm font-bold text-slate-900">
                  {validation.valid ? 'Image Validation Passed' : 'Image Validation Failed'}
                </h3>
              </div>

              {validation.valid && (
                <div className="mt-3 grid grid-cols-2 gap-2 text-xs">
                  <div className="rounded-lg bg-white p-2 border border-slate-200">
                    <div className="text-slate-500">Format</div>
                    <div className="font-bold text-slate-900">{validation.format}</div>
                  </div>
                  <div className="rounded-lg bg-white p-2 border border-slate-200">
                    <div className="text-slate-500">File Size</div>
                    <div className="font-bold text-slate-900">{validation.file_size_mb} MB</div>
                  </div>
                  <div className="rounded-lg bg-white p-2 border border-slate-200">
                    <div className="text-slate-500">Dimensions</div>
                    <div className="font-bold text-slate-900">
                      {validation.width} × {validation.height} px
                    </div>
                  </div>
                  <div className="rounded-lg bg-white p-2 border border-slate-200">
                    <div className="text-slate-500">Quality Rating</div>
                    <div className="font-bold capitalize text-emerald-700">
                      {String(validation.quality_rating || '').replace('_', ' ')}
                    </div>
                  </div>
                  {validation.blur_score != null && (
                    <div className="rounded-lg bg-white p-2 border border-slate-200">
                      <div className="text-slate-500">Sharpness</div>
                      <div className="font-bold text-slate-900">{validation.blur_score}</div>
                    </div>
                  )}
                  {validation.brightness != null && (
                    <div className="rounded-lg bg-white p-2 border border-slate-200">
                      <div className="text-slate-500">Brightness</div>
                      <div className="font-bold text-slate-900">{validation.brightness}/255</div>
                    </div>
                  )}
                </div>
              )}

              {validation.warnings?.length > 0 && (
                <ul className="mt-3 space-y-1 text-xs text-amber-800">
                  {validation.warnings.map((w, i) => (
                    <li key={i}>⚠ {w}</li>
                  ))}
                </ul>
              )}
              {validation.recommendations?.length > 0 && (
                <ul className="mt-2 space-y-1 text-xs text-slate-600">
                  {validation.recommendations.map((rec, i) => (
                    <li key={i}>💡 {rec}</li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>
      </div>

      <Toast message={toast?.message} type={toast?.type} onClose={() => setToast(null)} />
    </div>
  )
}
