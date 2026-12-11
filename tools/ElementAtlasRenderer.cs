using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.IO;
using System.Text.Json;

public sealed class AtlasPart
{
    public string kind { get; set; }
    public float[] position { get; set; }
    public float[] size { get; set; }
    public float radius { get; set; }
    public float height { get; set; }
    public int radial_segments { get; set; }
    public string slot { get; set; }
    public float[] rotation { get; set; }
}

public sealed class AtlasModel
{
    public string id { get; set; }
    public string category_id { get; set; }
    public string category { get; set; }
    public string group { get; set; }
    public string family { get; set; }
    public string audit_status { get; set; }
    public int variant { get; set; }
    public float width { get; set; }
    public float height { get; set; }
    public float depth { get; set; }
    public string mount { get; set; }
    public AtlasPart[] parts { get; set; }
}

public sealed class AtlasData
{
    public AtlasCategory[] categories { get; set; }
    public AtlasModel[] models { get; set; }
}

public sealed class AtlasCategory
{
    public string id { get; set; }
    public string label { get; set; }
    public string group { get; set; }
    public string family { get; set; }
    public int variant_count { get; set; }
}

public sealed class List<T>
{
    private T[] items = new T[0];
    public int Count { get { return items.Length; } }
    public T this[int index] { get { return items[index]; } set { items[index] = value; } }
    public void Add(T item)
    {
        Array.Resize(ref items, items.Length + 1);
        items[items.Length - 1] = item;
    }
    public T[] ToArray() { return (T[])items.Clone(); }
}

public static class ElementAtlasRenderer
{
    private struct V
    {
        public double X, Y, Z;
        public V(double x, double y, double z) { X = x; Y = y; Z = z; }
        public static V operator +(V a, V b) => new V(a.X + b.X, a.Y + b.Y, a.Z + b.Z);
        public static V operator -(V a, V b) => new V(a.X - b.X, a.Y - b.Y, a.Z - b.Z);
        public static V operator *(V a, double s) => new V(a.X * s, a.Y * s, a.Z * s);
    }
    private sealed class Face
    {
        public int[] Indices;
        public string Slot;
        public double Depth;
        public Face(int[] indices, string slot) { Indices = indices; Slot = slot; }
    }
    private sealed class ProjectedMesh
    {
        public List<V> Vertices = new List<V>();
        public List<Face> Faces = new List<Face>();
    }

    private const int ExpectedCategories = 800, VariantsPerCategory = 10;
    private const int Columns = 100, CategoriesPerRow = Columns / VariantsPerCategory;
    private const int TileWidth = 120, HeaderHeight = 20, TileBodyHeight = 98;
    private const int RowHeight = HeaderHeight + TileBodyHeight, TitleHeight = 46;
    private const int AtlasWidth = Columns * TileWidth;
    private const int AtlasHeight = TitleHeight + (ExpectedCategories / CategoriesPerRow) * RowHeight;
    private static readonly V Back = Normalize(new V(4.0, 3.2, 5.2));
    private static readonly V Right = Normalize(Cross(new V(0, 1, 0), Back));
    private static readonly V Up = Cross(Back, Right);
    private static readonly V Light = Normalize(new V(-0.4, 0.8, 0.7));

    public static void Render(string jsonPath, string outputPath, string progressPath)
    {
        var data = JsonSerializer.Deserialize<AtlasData>(File.ReadAllText(jsonPath), new JsonSerializerOptions { PropertyNameCaseInsensitive = true });
        if (data == null || data.categories == null || data.categories.Length != ExpectedCategories || data.models == null || data.models.Length != ExpectedCategories * VariantsPerCategory)
            throw new InvalidDataException("Expected exactly 800 categories and 8,000 element meshes in the atlas data.");
        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(outputPath)));
        Directory.CreateDirectory(Path.GetDirectoryName(Path.GetFullPath(progressPath)));
        int thumbWidth = 1000;
        int thumbHeight = (int)Math.Round((double)AtlasHeight * thumbWidth / AtlasWidth);
        using (var atlas = new Bitmap(AtlasWidth, AtlasHeight, PixelFormat.Format24bppRgb))
        using (var thumb = new Bitmap(thumbWidth, thumbHeight, PixelFormat.Format24bppRgb))
        using (var g = Graphics.FromImage(atlas))
        using (var tg = Graphics.FromImage(thumb))
        {
            PrepareGraphics(g); PrepareGraphics(tg);
            g.Clear(Color.FromArgb(238, 241, 245));
            tg.Clear(Color.FromArgb(238, 241, 245));
            using (var titleFont = new Font("Segoe UI", 17, FontStyle.Bold))
            using (var subFont = new Font("Segoe UI", 8.5f, FontStyle.Regular))
            using (var thumbTitleFont = new Font("Segoe UI", 8, FontStyle.Bold))
            using (var titleBrush = new SolidBrush(Color.FromArgb(28, 38, 51)))
            using (var subBrush = new SolidBrush(Color.FromArgb(82, 94, 108)))
            {
                g.DrawString("FACADE GEOMETRY ATLAS · AUDIT IN PROGRESS", titleFont, titleBrush, 18, 7);
                g.DrawString("Amber headers: pending review · Green headers: reviewed · C### maps to the accompanying inventory CSV", subFont, subBrush, 20, 31);
                tg.DrawString("EX-YUGOSLAV FACADE ATLAS · 8,000 MODELS", thumbTitleFont, titleBrush, 4, 3);
            }
            using (var categoryFont = new Font("Segoe UI", 9.5f, FontStyle.Bold))
            using (var tinyFont = new Font("Segoe UI", 7.2f, FontStyle.Regular))
            using (var thumbCategoryFont = new Font("Segoe UI", 2.8f, FontStyle.Bold))
            using (var thumbTinyFont = new Font("Segoe UI", 2.5f, FontStyle.Regular))
            using (var textBrush = new SolidBrush(Color.FromArgb(39, 49, 61)))
            using (var linePen = new Pen(Color.FromArgb(207, 214, 223), 0.6f))
            using (var groupPen = new Pen(Color.FromArgb(105, 118, 134), 1.1f))
            using (var headerBrushA = new SolidBrush(Color.FromArgb(221, 229, 238)))
            using (var headerBrushB = new SolidBrush(Color.FromArgb(231, 236, 242)))
            using (var pendingBrush = new SolidBrush(Color.FromArgb(255, 224, 172)))
            using (var reviewedBrush = new SolidBrush(Color.FromArgb(192, 230, 197)))
            using (var bodyBrushA = new SolidBrush(Color.FromArgb(250, 251, 252)))
            using (var bodyBrushB = new SolidBrush(Color.FromArgb(245, 247, 249)))
            {
                for (int i = 0; i < data.models.Length; i++)
                {
                    AtlasModel model = data.models[i];
                    int categoryIndex = i / VariantsPerCategory;
                    int variantIndex = i % VariantsPerCategory;
                    int categoryInRow = categoryIndex % CategoriesPerRow;
                    int row = categoryIndex / CategoriesPerRow;
                    int col = categoryInRow * VariantsPerCategory + variantIndex;
                    float x = col * TileWidth;
                    float y = TitleHeight + row * RowHeight;
                    RectangleF head = new RectangleF(x, y, TileWidth, HeaderHeight);
                    RectangleF body = new RectangleF(x, y + HeaderHeight, TileWidth, TileBodyHeight);
                    bool alt = (categoryIndex % 2) != 0;
                    Brush auditBrush = model.audit_status == "reviewed" ? reviewedBrush : pendingBrush;
                    g.FillRectangle(auditBrush, head);
                    g.FillRectangle(alt ? bodyBrushB : bodyBrushA, body);
                    tg.FillRectangle(auditBrush, x * thumbWidth / AtlasWidth, y * thumbWidth / AtlasWidth, TileWidth * thumbWidth / AtlasWidth, HeaderHeight * thumbWidth / AtlasWidth);
                    tg.FillRectangle(alt ? bodyBrushB : bodyBrushA, x * thumbWidth / AtlasWidth, (y + HeaderHeight) * thumbWidth / AtlasWidth, TileWidth * thumbWidth / AtlasWidth, TileBodyHeight * thumbWidth / AtlasWidth);

                    if (variantIndex == VariantsPerCategory - 1)
                    {
                        string catText = "C" + (categoryIndex + 1).ToString("D3") + " · " + model.category;
                        float categoryX = (categoryIndex % CategoriesPerRow) * VariantsPerCategory * TileWidth;
                        float thumbCategoryX = categoryX * thumbWidth / AtlasWidth;
                        g.DrawString(catText, categoryFont, textBrush, categoryX + 5, y + 3);
                        tg.DrawString("C" + (categoryIndex + 1).ToString("D3") + " " + model.category, thumbCategoryFont, textBrush, thumbCategoryX + 1, y * thumbWidth / AtlasWidth + 1);
                    }

                    ProjectedMesh mesh = BuildMesh(model);
                    DrawMesh(g, mesh, body, 1.0f);
                    DrawMesh(tg, mesh, new RectangleF(x * thumbWidth / AtlasWidth, (y + HeaderHeight) * thumbWidth / AtlasWidth, TileWidth * thumbWidth / AtlasWidth, TileBodyHeight * thumbWidth / AtlasWidth), (float)thumbWidth / AtlasWidth);
                    g.DrawString("V" + model.variant.ToString("D2"), tinyFont, textBrush, x + 4, y + HeaderHeight + TileBodyHeight - 14);
                    tg.DrawString("V" + model.variant.ToString("D2"), thumbTinyFont, textBrush, x * thumbWidth / AtlasWidth + 1, (y + HeaderHeight + TileBodyHeight - 8) * thumbWidth / AtlasWidth);
                    g.DrawRectangle(linePen, x, y, TileWidth, RowHeight);
                    tg.DrawRectangle(linePen, x * thumbWidth / AtlasWidth, y * thumbWidth / AtlasWidth, TileWidth * thumbWidth / AtlasWidth, RowHeight * thumbWidth / AtlasWidth);
                    SaveJpeg(thumb, progressPath, 48L);

                    if ((i + 1) % 100 == 0 || i + 1 == data.models.Length)
                    {
                        Console.WriteLine("MOSAIC_UPDATED " + (i + 1) + "/8000 · C" + (categoryIndex + 1).ToString("D3") + " " + model.category + " V" + model.variant.ToString("D2"));
                    }
                    if (variantIndex == VariantsPerCategory - 1)
                    {
                        g.DrawLine(groupPen, x + TileWidth, y, x + TileWidth, y + RowHeight);
                        tg.DrawLine(groupPen, (x + TileWidth) * thumbWidth / AtlasWidth, y * thumbWidth / AtlasWidth, (x + TileWidth) * thumbWidth / AtlasWidth, (y + RowHeight) * thumbWidth / AtlasWidth);
                    }
                }
            }
            SaveJpeg(atlas, outputPath, 91L);
        }
        Console.WriteLine("MOSAIC_READY " + outputPath + " · " + AtlasWidth + "×" + AtlasHeight + " · 800 categories × 10 variants");
    }

    private static void PrepareGraphics(Graphics g)
    {
        g.SmoothingMode = SmoothingMode.AntiAlias;
        g.InterpolationMode = InterpolationMode.HighQualityBicubic;
        g.PixelOffsetMode = PixelOffsetMode.HighQuality;
        g.TextRenderingHint = System.Drawing.Text.TextRenderingHint.AntiAliasGridFit;
    }

    private static void SaveJpeg(Image image, string path, long quality)
    {
        var codec = Array.Find(ImageCodecInfo.GetImageEncoders(), x => x.MimeType == "image/jpeg");
        using (var pars = new EncoderParameters(1))
        {
            pars.Param[0] = new EncoderParameter(Encoder.Quality, quality);
            image.Save(path, codec, pars);
        }
    }

    private static ProjectedMesh BuildMesh(AtlasModel model)
    {
        var mesh = new ProjectedMesh();
        foreach (var part in model.parts ?? Array.Empty<AtlasPart>())
        {
            int baseIndex = mesh.Vertices.Count;
            var rotation = part.rotation ?? new float[] { 0, 0, 0 };
            V TranslateRotate(V v)
            {
                double cx = Math.Cos(rotation[0]), sx = Math.Sin(rotation[0]);
                double cy = Math.Cos(rotation[1]), sy = Math.Sin(rotation[1]);
                double cz = Math.Cos(rotation[2]), sz = Math.Sin(rotation[2]);
                double y1 = v.Y * cx - v.Z * sx, z1 = v.Y * sx + v.Z * cx;
                double x2 = v.X * cy + z1 * sy, z2 = -v.X * sy + z1 * cy;
                double x3 = x2 * cz - y1 * sz, y3 = x2 * sz + y1 * cz;
                return new V(x3 + part.position[0], y3 + part.position[1], z2 + part.position[2]);
            }
            if (part.kind == "cylinder")
            {
                int n = Math.Max(5, part.radial_segments);
                for (int ring = 0; ring < 2; ring++)
                {
                    double yy = ring == 0 ? -part.height / 2.0 : part.height / 2.0;
                    for (int j = 0; j < n; j++)
                    {
                        double a = 2.0 * Math.PI * j / n;
                        mesh.Vertices.Add(TranslateRotate(new V(part.radius * Math.Cos(a), yy, part.radius * Math.Sin(a))));
                    }
                }
                for (int j = 0; j < n; j++)
                {
                    int k = (j + 1) % n;
                mesh.Faces.Add(new Face(new[] { baseIndex + j, baseIndex + k, baseIndex + n + k, baseIndex + n + j }, part.slot));
                }
                int[] bottom = new int[n], top = new int[n];
                for (int j = 0; j < n; j++) { bottom[j] = baseIndex + n - 1 - j; top[j] = baseIndex + n + j; }
                mesh.Faces.Add(new Face(bottom, part.slot));
                mesh.Faces.Add(new Face(top, part.slot));
            }
            else
            {
                double hx = part.size[0] / 2.0, hy = part.size[1] / 2.0, hz = part.size[2] / 2.0;
                V[] corners = {
                    new V(-hx,-hy,-hz), new V(hx,-hy,-hz), new V(hx,hy,-hz), new V(-hx,hy,-hz),
                    new V(-hx,-hy,hz), new V(hx,-hy,hz), new V(hx,hy,hz), new V(-hx,hy,hz)
                };
                foreach (var corner in corners) mesh.Vertices.Add(TranslateRotate(corner));
                int[][] faces = {
                    new[] {0,1,2,3}, new[] {4,7,6,5}, new[] {0,4,5,1},
                    new[] {1,5,6,2}, new[] {2,6,7,3}, new[] {3,7,4,0}
                };
                foreach (var f in faces)
                {
                    int[] indices = new int[f.Length];
                    for (int j = 0; j < f.Length; j++) indices[j] = baseIndex + f[j];
                    mesh.Faces.Add(new Face(indices, part.slot));
                }
            }
        }
        return mesh;
    }

    private static void DrawMesh(Graphics g, ProjectedMesh mesh, RectangleF rect, float outputScale)
    {
        if (mesh.Vertices.Count == 0 || mesh.Faces.Count == 0) return;
        var projected = new PointF[mesh.Vertices.Count];
        var depths = new double[mesh.Vertices.Count];
        double minX = double.PositiveInfinity, maxX = double.NegativeInfinity;
        double minY = double.PositiveInfinity, maxY = double.NegativeInfinity;
        for (int i = 0; i < mesh.Vertices.Count; i++)
        {
            V p = mesh.Vertices[i];
            double px = Dot(p, Right), py = Dot(p, Up);
            depths[i] = Dot(p, Back);
            minX = Math.Min(minX, px); maxX = Math.Max(maxX, px);
            minY = Math.Min(minY, py); maxY = Math.Max(maxY, py);
            projected[i] = new PointF((float)px, (float)py);
        }
        double rangeX = Math.Max(0.01, maxX - minX), rangeY = Math.Max(0.01, maxY - minY);
        float margin = Math.Max(3, rect.Width * 0.08f);
        double scale = Math.Min((rect.Width - margin * 2) / rangeX, (rect.Height - margin * 2 - 7) / rangeY);
        float cx = rect.X + rect.Width * 0.5f;
        float cy = rect.Y + rect.Height * 0.49f;
        for (int i = 0; i < projected.Length; i++)
            projected[i] = new PointF(cx + (float)((projected[i].X - (minX + maxX) * 0.5) * scale), cy - (float)((projected[i].Y - (minY + maxY) * 0.5) * scale));
        Face[] orderedFaces = mesh.Faces.ToArray();
        foreach (var f in orderedFaces)
        {
            double depthSum = 0;
            for (int i = 0; i < f.Indices.Length; i++) depthSum += depths[f.Indices[i]];
            f.Depth = depthSum / Math.Max(1, f.Indices.Length);
        }
        Array.Sort(orderedFaces, (a, b) => a.Depth.CompareTo(b.Depth));
        foreach (var f in orderedFaces)
        {
            if (f.Indices.Length < 3) continue;
            PointF[] polygon = new PointF[f.Indices.Length];
            for (int i = 0; i < f.Indices.Length; i++) polygon[i] = projected[f.Indices[i]];
            V p0 = mesh.Vertices[f.Indices[0]], p1 = mesh.Vertices[f.Indices[1]], p2 = mesh.Vertices[f.Indices[2]];
            V normal = Normalize(Cross(p1 - p0, p2 - p0));
            double light = 0.55 + 0.45 * Math.Abs(Dot(normal, Light));
            using (var brush = new SolidBrush(Shade(SlotColor(f.Slot), light))) g.FillPolygon(brush, polygon);
            using (var pen = new Pen(Color.FromArgb(85, 32, 39, 46), Math.Max(0.25f, 0.45f * outputScale))) g.DrawPolygon(pen, polygon);
        }
    }

    private static Color SlotColor(string slot)
    {
        switch ((slot ?? "body").ToLowerInvariant())
        {
            case "glass": return Color.FromArgb(74, 111, 137);
            case "metal": return Color.FromArgb(76, 86, 96);
            case "void": return Color.FromArgb(35, 42, 49);
            case "trim": return Color.FromArgb(225, 214, 190);
            case "roof": return Color.FromArgb(148, 88, 65);
            default: return Color.FromArgb(187, 169, 139);
        }
    }
    private static Color Shade(Color c, double f) => Color.FromArgb((int)(c.R * f), (int)(c.G * f), (int)(c.B * f));
    private static double Dot(V a, V b) => a.X * b.X + a.Y * b.Y + a.Z * b.Z;
    private static V Cross(V a, V b) => new V(a.Y * b.Z - a.Z * b.Y, a.Z * b.X - a.X * b.Z, a.X * b.Y - a.Y * b.X);
    private static V Normalize(V a) { double n = Math.Sqrt(Dot(a, a)); return n < 1e-12 ? new V(0, 1, 0) : a * (1.0 / n); }
}
