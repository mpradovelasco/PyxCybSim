// Owned, facts-only verifier. Never installs certificates or admits build inputs.
// API contracts: Microsoft Learn PackageDigitalSignature.Verify/SignedParts;
// CryptVerifyTimeStampSignature, CertGetCertificateChain and chain policy APIs.
// Timestamp input binding: dotnet/sign ff8f913d254d8e98a624fad562aee8d44ea0308f,
// OpcPackageTimestampBuilder.cs: RFC3161 hashes decoded XML SignatureValue.
using System;
using System.IO;
using System.IO.Packaging;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Security.Cryptography.X509Certificates;
using System.Text;
using System.Xml;

internal static class VerifyMsvcOpc
{
    const string Ds = "http://www.w3.org/2000/09/xmldsig#";
    const string Opc = "http://schemas.openxmlformats.org/package/2006/digital-signature";
    const string CodeSigning = "1.3.6.1.5.5.7.3.3";
    const string TimeStamping = "1.3.6.1.5.5.7.3.8";
    const string C14n = "http://www.w3.org/TR/2001/REC-xml-c14n-20010315";
    const string RsaSha256 = "http://www.w3.org/2001/04/xmldsig-more#rsa-sha256";
    const string Sha256 = "http://www.w3.org/2001/04/xmlenc#sha256";
    const string RelationshipTransform = "http://schemas.openxmlformats.org/package/2006/RelationshipTransform";
    const uint ChainFlags = 0x40000000 | 0x08000000 | 0x00000100;
    // REVOCATION_CHECK_CHAIN_EXCLUDE_ROOT | REVOCATION_ACCUMULATIVE_TIMEOUT |
    // DISABLE_AUTH_ROOT_AUTO_UPDATE. No ignore/offline flags or TIMESTAMP_TIME.
    // Historical pTime follows .NET runtime f19a95b83639f33fb629ab204fc930aba62c4e5b,
    // ChainPal.Windows.BuildChain.cs and X509ChainPolicy.VerificationTime.
    // A current issuer chain is retained as observation. Historical signatures
    // require the complete path at pTime, current trusted root, and independent
    // current revocation of every non-root certificate, not CA validity today.

    [StructLayout(LayoutKind.Sequential)] struct Blob { public uint Size; public IntPtr Data; }
    [StructLayout(LayoutKind.Sequential)] struct Algorithm { public IntPtr Oid; public Blob Parameters; }
    [StructLayout(LayoutKind.Sequential)] struct TimestampContext { public uint Size; public IntPtr Encoded; public IntPtr Info; }
    [StructLayout(LayoutKind.Sequential)] struct TimestampInfo
    {
        public uint Version; public IntPtr Policy; public Algorithm Hash; public Blob Imprint;
        public Blob Serial; public long Time; public IntPtr Accuracy; public int Ordering;
        public Blob Nonce; public Blob Tsa; public uint ExtensionCount; public IntPtr Extensions;
    }
    [StructLayout(LayoutKind.Sequential)] struct TimestampAccuracy { public uint Seconds, Milliseconds, Microseconds; }
    [StructLayout(LayoutKind.Sequential)] struct Usage { public uint Count; public IntPtr Oids; }
    [StructLayout(LayoutKind.Sequential)] struct UsageMatch { public uint Type; public Usage Usage; }
    [StructLayout(LayoutKind.Sequential)] struct ChainPara
    {
        public uint Size; public UsageMatch RequestedUsage; public UsageMatch Issuance;
        public uint UrlTimeout; public int CheckFreshness; public uint Freshness;
        public IntPtr CacheResync; public IntPtr StrongSign; public uint StrongSignFlags;
    }
    [StructLayout(LayoutKind.Sequential)] struct TrustStatus { public uint Error, Info; }
    [StructLayout(LayoutKind.Sequential)] struct ChainPrefix { public uint Size; public TrustStatus Trust; public uint Count; public IntPtr Chains; }
    [StructLayout(LayoutKind.Sequential)] struct SimpleChainPrefix { public uint Size; public TrustStatus Trust; public uint Count; public IntPtr Elements; }
    [StructLayout(LayoutKind.Sequential)] struct ElementPrefix { public uint Size; public IntPtr Certificate; }
    [StructLayout(LayoutKind.Sequential)] struct PolicyPara { public uint Size, Flags; public IntPtr Extra; }
    [StructLayout(LayoutKind.Sequential)] struct PolicyStatus { public uint Size, Error; public int Chain, Element; public IntPtr Extra; }
    [StructLayout(LayoutKind.Sequential)] struct TimestampPolicy { public uint Size, RegistryFlags; public int Commercial; }
    [StructLayout(LayoutKind.Sequential)] struct RevocationPara
    {
        public uint Size; public IntPtr Issuer; public uint StoreCount; public IntPtr Stores, CrlStore, Time;
        public uint UrlTimeout; public int CheckFreshness; public uint Freshness;
        public IntPtr CurrentTime, CrlInfo, CacheResync, Chain;
    }
    [StructLayout(LayoutKind.Sequential)] struct RevocationStatus
    { public uint Size, Index, Error, Reason; public int HasFreshness; public uint Freshness; }
    [StructLayout(LayoutKind.Sequential)] struct RevocationChainPara
    {
        public uint Size; public IntPtr Engine, Store; public uint Flags, UrlTimeout;
        public IntPtr CurrentTime, CacheResync; public uint MaxUrlBytes;
    }

    [DllImport("crypt32.dll", SetLastError = true)] [return: MarshalAs(UnmanagedType.Bool)]
    static extern bool CryptVerifyTimeStampSignature(byte[] content, uint contentSize, byte[] data, uint dataSize,
        IntPtr extraStore, out IntPtr context, out IntPtr signer, out IntPtr store);
    [DllImport("crypt32.dll")] static extern void CryptMemFree(IntPtr memory);
    [DllImport("crypt32.dll")] [return: MarshalAs(UnmanagedType.Bool)] static extern bool CertFreeCertificateContext(IntPtr context);
    [DllImport("crypt32.dll")] [return: MarshalAs(UnmanagedType.Bool)] static extern bool CertCloseStore(IntPtr store, uint flags);
    [DllImport("crypt32.dll", SetLastError = true)] [return: MarshalAs(UnmanagedType.Bool)]
    static extern bool CertGetCertificateChain(IntPtr engine, IntPtr certificate, ref long time, IntPtr extraStore,
        ref ChainPara parameters, uint flags, IntPtr reserved, out IntPtr context);
    [DllImport("crypt32.dll")] static extern void CertFreeCertificateChain(IntPtr chain);
    [DllImport("crypt32.dll", SetLastError = true)] [return: MarshalAs(UnmanagedType.Bool)]
    static extern bool CertVerifyCertificateChainPolicy(IntPtr policy, IntPtr chain, ref PolicyPara parameters, ref PolicyStatus status);
    [DllImport("crypt32.dll", SetLastError = true)] [return: MarshalAs(UnmanagedType.Bool)]
    static extern bool CertVerifyRevocation(uint encoding, uint type, uint count, IntPtr contexts, uint flags,
        ref RevocationPara parameters, ref RevocationStatus status);

    static Dictionary<string, object> Obj(params object[] pairs)
    {
        var result = new Dictionary<string, object>();
        for (int i = 0; i < pairs.Length; i += 2) result.Add((string)pairs[i], pairs[i + 1]);
        return result;
    }
    static string Hash(byte[] value) { using (var hash = SHA256.Create()) return BitConverter.ToString(hash.ComputeHash(value)).Replace("-", "").ToLowerInvariant(); }
    static string Hash(Stream stream) { using (var hash = SHA256.Create()) return BitConverter.ToString(hash.ComputeHash(stream)).Replace("-", "").ToLowerInvariant(); }
    static string Hex(uint value) { return "0x" + value.ToString("x8", CultureInfo.InvariantCulture); }
    static string Utc(DateTime value) { return value.ToUniversalTime().ToString("o", CultureInfo.InvariantCulture); }
    static string PublicName(string value) { return value.Contains("Microsoft") ? value : "NON_MICROSOFT_NAME_REDACTED"; }
    static T Read<T>(IntPtr pointer) { return (T)Marshal.PtrToStructure(pointer, typeof(T)); }
    static bool Within(X509Certificate2 certificate, DateTime time) { return time >= certificate.NotBefore.ToUniversalTime() && time <= certificate.NotAfter.ToUniversalTime(); }

    static void AssertLayouts()
    {
        if (IntPtr.Size != 8 || Marshal.SizeOf(typeof(TimestampContext)) != 24 || Marshal.SizeOf(typeof(TimestampInfo)) != 144 ||
            Marshal.OffsetOf(typeof(TimestampInfo), "Time").ToInt32() != 72 || Marshal.SizeOf(typeof(ChainPara)) != 96 ||
            Marshal.SizeOf(typeof(PolicyPara)) != 16 || Marshal.SizeOf(typeof(PolicyStatus)) != 24 ||
            Marshal.SizeOf(typeof(TimestampPolicy)) != 12 || Marshal.SizeOf(typeof(RevocationPara)) != 96 ||
            Marshal.OffsetOf(typeof(RevocationPara), "CurrentTime").ToInt32() != 64 ||
            Marshal.SizeOf(typeof(RevocationStatus)) != 24 || Marshal.SizeOf(typeof(RevocationChainPara)) != 56)
            throw new InvalidOperationException("Unsupported native layout");
    }

    static Dictionary<string, object> CertificateFacts(X509Certificate2 certificate, string requiredUsage)
    {
        var usages = new List<string>(); bool critical = false;
        foreach (X509Extension extension in certificate.Extensions)
        {
            if (extension.Oid.Value != "2.5.29.37") continue;
            var eku = new X509EnhancedKeyUsageExtension(extension, extension.Critical);
            critical = eku.Critical;
            foreach (Oid oid in eku.EnhancedKeyUsages) usages.Add(oid.Value);
        }
        string[] names = certificate.SubjectName.Decode(X500DistinguishedNameFlags.UseNewLines).Split('\n').Select(x => x.Trim()).ToArray();
        string[] commonNames = names.Where(x => x.StartsWith("CN=", StringComparison.Ordinal)).ToArray();
        string[] organizations = names.Where(x => x.StartsWith("O=", StringComparison.Ordinal)).ToArray();
        string cn = commonNames.Length == 1 ? commonNames[0].Substring(3) : "";
        string organization = organizations.Length == 1 ? organizations[0].Substring(2) : "";
        bool microsoft = cn == "Microsoft Corporation" && organization == "Microsoft Corporation";
        return Obj("der_sha256", Hash(certificate.RawData), "subject", PublicName(certificate.Subject), "issuer", PublicName(certificate.Issuer),
            "subject_cn", cn, "subject_o", organization,
            "not_before_utc", Utc(certificate.NotBefore), "not_after_utc", Utc(certificate.NotAfter),
            "eku", usages, "eku_critical", critical, "required_eku_present", usages.Contains(requiredUsage),
            "tsa_eku_exclusive_and_critical", requiredUsage == TimeStamping && usages.Count == 1 && critical && usages[0] == TimeStamping,
            "publisher_name_exact_microsoft", microsoft);
    }

    static Dictionary<string, object> Policy(IntPtr chain, int policy, bool timestamp)
    {
        IntPtr extra = IntPtr.Zero;
        try
        {
            if (timestamp)
            {
                var value = new TimestampPolicy { Size = (uint)Marshal.SizeOf(typeof(TimestampPolicy)), RegistryFlags = 0, Commercial = 0 };
                extra = Marshal.AllocHGlobal(Marshal.SizeOf(typeof(TimestampPolicy))); Marshal.StructureToPtr(value, extra, false);
            }
            // The publisher XML signature has no CMSG_SIGNER_INFO. The documented
            // optional extra pointer is NULL; this is an observation, not an
            // assertion of a fully qualified Authenticode signer-info contract.
            var para = new PolicyPara { Size = (uint)Marshal.SizeOf(typeof(PolicyPara)), Flags = 0, Extra = extra };
            var status = new PolicyStatus { Size = (uint)Marshal.SizeOf(typeof(PolicyStatus)), Extra = IntPtr.Zero };
            bool returned = CertVerifyCertificateChainPolicy(new IntPtr(policy), chain, ref para, ref status);
            return Obj("policy_id", policy, "api_returned_true", returned, "dw_error", Hex(status.Error),
                "win32_error", returned ? 0 : Marshal.GetLastWin32Error(), "satisfied", returned && status.Error == 0,
                "chain_index", status.Chain, "element_index", status.Element, "policy_flags", 0,
                "extra_registry_flags_explicit_zero", timestamp, "publisher_signer_info_contract_pending", policy == 2);
        }
        finally { if (extra != IntPtr.Zero) Marshal.FreeHGlobal(extra); }
    }

    static bool IsCa(X509Certificate2 certificate)
    {
        foreach (X509Extension extension in certificate.Extensions)
            if (extension.Oid.Value == "2.5.29.19")
                return new X509BasicConstraintsExtension(extension, extension.Critical).CertificateAuthority;
        return false;
    }

    // Independent current revocation checks do not validate/ignore expiration.
    // The issuer comes from the authenticated historical path; its root is
    // separately checked against current OS trust before these queries.
    // Unknown/offline/revoked all fail; no reason/date waiver for an old token.
    static Dictionary<string, object> CurrentRevocation(X509Certificate2 leaf, X509Certificate2 issuer,
        DateTime now, IntPtr store)
    {
        IntPtr contexts = IntPtr.Zero, time = IntPtr.Zero, stores = IntPtr.Zero, chain = IntPtr.Zero;
        try
        {
            contexts = Marshal.AllocHGlobal(IntPtr.Size); Marshal.WriteIntPtr(contexts, leaf.Handle);
            time = Marshal.AllocHGlobal(8); Marshal.WriteInt64(time, now.ToFileTimeUtc());
            if (store != IntPtr.Zero) { stores = Marshal.AllocHGlobal(IntPtr.Size); Marshal.WriteIntPtr(stores, store); }
            var chainPara = new RevocationChainPara { Size = (uint)Marshal.SizeOf(typeof(RevocationChainPara)),
                Store = store, Flags = ChainFlags, UrlTimeout = 15000, CurrentTime = time };
            chain = Marshal.AllocHGlobal(Marshal.SizeOf(typeof(RevocationChainPara)));
            Marshal.StructureToPtr(chainPara, chain, false);
            var para = new RevocationPara { Size = (uint)Marshal.SizeOf(typeof(RevocationPara)), Issuer = issuer.Handle,
                StoreCount = store == IntPtr.Zero ? 0U : 1U, Stores = stores, Time = time, CurrentTime = time,
                UrlTimeout = 15000, Chain = chain };
            var status = new RevocationStatus { Size = (uint)Marshal.SizeOf(typeof(RevocationStatus)) };
            // X509_ASN_ENCODING, CERT_CONTEXT_REVOCATION_TYPE, one leaf;
            // CERT_VERIFY_REV_ACCUMULATIVE_TIMEOUT_FLAG, not chain/cache-only.
            bool returned = CertVerifyRevocation(1, 1, 1, contexts, 4, ref para, ref status);
            return Obj("api_returned_true", returned, "dw_error", Hex(status.Error), "reason", status.Reason,
                "win32_error", returned ? 0 : Marshal.GetLastWin32Error(), "context_count", 1,
                "leaf_der_sha256", Hash(leaf.RawData), "issuer_der_sha256", Hash(issuer.RawData),
                "evaluation_time_utc", Utc(now), "freshness_current_time_utc", Utc(now),
                "revocation_flags", "0x00000004", "url_timeout_ms", 15000,
                "ocsp_chain_flags", Hex(ChainFlags), "automatic_root_update_disabled", true,
                "ignore_flags", 0, "has_freshness_time", status.HasFreshness != 0,
                "freshness_seconds", status.Freshness, "satisfied", returned && status.Error == 0);
        }
        finally
        {
            if (chain != IntPtr.Zero) Marshal.FreeHGlobal(chain);
            if (stores != IntPtr.Zero) Marshal.FreeHGlobal(stores);
            if (time != IntPtr.Zero) Marshal.FreeHGlobal(time);
            if (contexts != IntPtr.Zero) Marshal.FreeHGlobal(contexts);
        }
    }

    static Dictionary<string, object> Chain(X509Certificate2 certificate, string usage, DateTime timestamp,
        DateTime currentTime, IntPtr extraStore, bool tsa, bool historicalLeaf, bool rootOnly = false)
    {
        IntPtr oid = IntPtr.Zero, oids = IntPtr.Zero, chain = IntPtr.Zero;
        try
        {
            oid = Marshal.StringToHGlobalAnsi(usage); oids = Marshal.AllocHGlobal(IntPtr.Size); Marshal.WriteIntPtr(oids, oid);
            var para = new ChainPara { Size = (uint)Marshal.SizeOf(typeof(ChainPara)), UrlTimeout = 15000,
                RequestedUsage = new UsageMatch { Type = 0, Usage = new Usage { Count = 1, Oids = oids } } };
            long time = timestamp.ToFileTimeUtc();
            bool returned = CertGetCertificateChain(IntPtr.Zero, certificate.Handle, ref time, extraStore, ref para, ChainFlags, IntPtr.Zero, out chain);
            var result = Obj("api_returned_true", returned, "win32_error", returned ? 0 : Marshal.GetLastWin32Error(),
                "chain_flags", Hex(ChainFlags), "verification_time_utc", Utc(timestamp),
                "role", historicalLeaf ? "HISTORICAL_LEAF_CHAIN" : rootOnly ? "CURRENT_ROOT_CHAIN" : "CURRENT_ISSUER_CHAIN",
                "requested_usage_oid", usage, "certificate_is_ca", IsCa(certificate),
                "revocation_evaluation_time_utc", Utc(timestamp), "revocation_information_must_be_current", true,
                "automatic_root_update_disabled", true, "ignore_flags", 0, "url_timeout_ms", para.UrlTimeout);
            if (!returned || chain == IntPtr.Zero) { result.Add("satisfied", false); return result; }
            var prefix = Read<ChainPrefix>(chain); result.Add("trust_error", Hex(prefix.Trust.Error)); result.Add("trust_info", Hex(prefix.Trust.Info));
            var elements = new List<object>(); var certificatePath = new List<byte[]>(); byte[] issuerBytes = null;
            if (prefix.Count == 0 || prefix.Count > 16) throw new InvalidDataException("Invalid chain count");
            var simple = Read<SimpleChainPrefix>(Marshal.ReadIntPtr(prefix.Chains));
            if (simple.Count == 0 || simple.Count > 32) throw new InvalidDataException("Invalid element count");
            for (int i = 0; i < simple.Count; i++)
            {
                var element = Read<ElementPrefix>(Marshal.ReadIntPtr(simple.Elements, i * IntPtr.Size));
                using (var cert = new X509Certificate2(element.Certificate))
                {
                    elements.Add(Obj("der_sha256", Hash(cert.RawData), "subject", PublicName(cert.Subject), "issuer", PublicName(cert.Issuer)));
                    certificatePath.Add(cert.RawData);
                    if (i == 1) issuerBytes = cert.RawData;
                }
            }
            result.Add("first_chain_elements", elements);
            var basePolicy = Policy(chain, 1, false);
            result.Add("base_policy", basePolicy);
            // OPC certificate policy is BASE + RequestedUsage. The format-
            // specific Authenticode results remain observations, not a fabricated
            // CMSG_SIGNER_INFO for an XML signer, and are never applied to a CA.
            result.Add("purpose_policy_observation", historicalLeaf ? Policy(chain, tsa ? 3 : 2, tsa) : Obj("not_applied_to_ca", true));
            bool nativeSatisfied = prefix.Trust.Error == 0 && (bool)basePolicy["satisfied"];
            result.Add("root_der_sha256", ((Dictionary<string, object>)elements[elements.Count - 1])["der_sha256"]);
            result.Add("historical_chain_checks_satisfied", historicalLeaf && nativeSatisfied);
            if (historicalLeaf)
            {
                if (issuerBytes != null)
                    using (var issuer = new X509Certificate2(issuerBytes))
                    {
                        var current = Chain(issuer, usage, currentTime, currentTime, extraStore, tsa, false);
                        result.Add("current_issuer_chain", current);
                        bool samePath = false;
                        if (current.ContainsKey("first_chain_elements"))
                        {
                            var historicalPath = elements.Skip(1).Cast<Dictionary<string, object>>().Select(x => (string)x["der_sha256"]);
                            var currentPath = ((List<object>)current["first_chain_elements"]).Cast<Dictionary<string, object>>().Select(x => (string)x["der_sha256"]);
                            samePath = historicalPath.SequenceEqual(currentPath, StringComparer.Ordinal);
                        }
                        result.Add("same_issuer_path_and_root_der", samePath);
                    }
                bool rootSatisfied = false;
                using (var root = new X509Certificate2(certificatePath[certificatePath.Count - 1]))
                {
                    var currentRoot = Chain(root, usage, currentTime, currentTime, extraStore, tsa, false, true);
                    result.Add("current_root_chain", currentRoot);
                    rootSatisfied = IsCa(root) && (bool)currentRoot["satisfied"];
                }
                var revocations = new List<object>();
                if (nativeSatisfied && rootSatisfied)
                    for (int i = 0; i + 1 < certificatePath.Count; i++)
                        using (var subject = new X509Certificate2(certificatePath[i]))
                        using (var issuer = new X509Certificate2(certificatePath[i + 1]))
                            revocations.Add(CurrentRevocation(subject, issuer, currentTime, extraStore));
                result.Add("current_path_revocations", revocations);
                if (revocations.Count > 0) result.Add("current_leaf_revocation", revocations[0]);
                result.Add("satisfied", nativeSatisfied && rootSatisfied && revocations.Count == certificatePath.Count - 1 &&
                    revocations.Count > 0 && revocations.Cast<Dictionary<string, object>>().All(x => (bool)x["satisfied"]));
            }
            else result.Add("satisfied", nativeSatisfied && IsCa(certificate));
            // No policy is inferred from an embedded root or issuer string.
            result.Add("root_pinning", "PENDING_INDEPENDENT_POLICY_REVIEW");
            return result;
        }
        finally
        {
            if (chain != IntPtr.Zero) CertFreeCertificateChain(chain);
            if (oids != IntPtr.Zero) Marshal.FreeHGlobal(oids);
            if (oid != IntPtr.Zero) Marshal.FreeHGlobal(oid);
        }
    }

    static Dictionary<string, object> Timestamp(byte[] token, byte[] signatureValue, X509Certificate2 publisher)
    {
        IntPtr context = IntPtr.Zero, signer = IntPtr.Zero, store = IntPtr.Zero;
        try
        {
            bool valid = CryptVerifyTimeStampSignature(token, (uint)token.Length, signatureValue, (uint)signatureValue.Length,
                IntPtr.Zero, out context, out signer, out store);
            var result = Obj("api_signature_and_imprint_valid", valid, "win32_error", valid ? 0 : Marshal.GetLastWin32Error(),
                "token_sha256", Hash(token), "bound_signature_value_sha256", Hash(signatureValue));
            if (!valid || context == IntPtr.Zero || signer == IntPtr.Zero) return result;
            var ctx = Read<TimestampContext>(context); var info = Read<TimestampInfo>(ctx.Info);
            DateTime when = DateTime.FromFileTimeUtc(info.Time);
            DateTime currentTime = DateTime.UtcNow;
            result.Add("authenticated_time_utc", Utc(when)); result.Add("timestamp_version", info.Version);
            result.Add("hash_oid", Marshal.PtrToStringAnsi(info.Hash.Oid)); result.Add("policy_oid", Marshal.PtrToStringAnsi(info.Policy));
            result.Add("not_in_future", when <= currentTime); result.Add("publisher_leaf_valid_at_timestamp", Within(publisher, when));
            result.Add("current_chain_evaluation_time_utc", Utc(currentTime));
            using (var tsa = new X509Certificate2(signer))
            {
                result.Add("tsa", CertificateFacts(tsa, TimeStamping)); result.Add("tsa_leaf_valid_at_timestamp", Within(tsa, when));
                result.Add("tsa_chain", Chain(tsa, TimeStamping, when, currentTime, store, true, true));
                result.Add("publisher_chain", Chain(publisher, CodeSigning, when, currentTime, store, false, true));
            }
            result.Add("tsa_policy_allowlist", "PENDING_INDEPENDENT_POLICY_REVIEW");
            return result;
        }
        finally
        {
            if (signer != IntPtr.Zero) CertFreeCertificateContext(signer);
            if (context != IntPtr.Zero) CryptMemFree(context);
            if (store != IntPtr.Zero) CertCloseStore(store, 0);
        }
    }

    static XmlDocument SignatureXml(PackagePart part)
    {
        var settings = new XmlReaderSettings { DtdProcessing = DtdProcessing.Prohibit, XmlResolver = null, MaxCharactersInDocument = 4194304 };
        var doc = new XmlDocument { PreserveWhitespace = true, XmlResolver = null };
        using (Stream stream = part.GetStream(FileMode.Open, FileAccess.Read)) using (var reader = XmlReader.Create(stream, settings)) doc.Load(reader);
        var manager = new XmlNamespaceManager(doc.NameTable); manager.AddNamespace("ds", Ds);
        if (doc.SelectNodes("//ds:RetrievalMethod", manager).Count != 0) throw new InvalidDataException("External key retrieval is not permitted");
        // Package-provided XSLT/XPath/external transforms are never executed.
        // These are the algorithms observed in the selected Microsoft packages.
        foreach (XmlElement node in doc.SelectNodes("//ds:CanonicalizationMethod | //ds:SignatureMethod | //ds:DigestMethod | //ds:Transform", manager))
        {
            string algorithm = node.GetAttribute("Algorithm");
            bool allowed = node.LocalName == "CanonicalizationMethod" ? algorithm == C14n :
                node.LocalName == "SignatureMethod" ? algorithm == RsaSha256 :
                node.LocalName == "DigestMethod" ? algorithm == Sha256 : algorithm == C14n || algorithm == RelationshipTransform;
            if (!allowed) throw new InvalidDataException("Unapproved signature algorithm or transform");
        }
        foreach (XmlElement reference in doc.SelectNodes("//ds:Reference", manager))
        {
            string uri = reference.GetAttribute("URI"); string path = Uri.UnescapeDataString(uri.Split('?')[0]);
            if (!(uri.StartsWith("/") || uri.StartsWith("#")) || uri.StartsWith("//") || path.Contains(":") || path.Contains("\\") ||
                path.Split('/').Any(x => x == ".." || x == ".")) throw new InvalidDataException("Non-internal signature reference");
        }
        return doc;
    }

    static Dictionary<string, object> Inspect(string path)
    {
        AssertLayouts();
        if (Path.GetExtension(path).ToLowerInvariant() != ".vsix") throw new InvalidDataException("Only VSIX inputs");
        using (var file = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
        {
            string inputHash = Hash(file); file.Position = 0;
            using (Package package = Package.Open(file, FileMode.Open, FileAccess.Read))
            {
                var manager = new PackageDigitalSignatureManager(package);
                if (manager.Signatures.Count != 1) throw new InvalidDataException("Exactly one OPC signature required");
                var signature = manager.Signatures[0]; XmlDocument xml = SignatureXml(signature.SignaturePart);
                var ns = new XmlNamespaceManager(xml.NameTable); ns.AddNamespace("ds", Ds); ns.AddNamespace("opc", Opc);
                XmlNodeList values = xml.SelectNodes("/ds:Signature/ds:SignatureValue", ns);
                XmlNodeList times = xml.SelectNodes("/ds:Signature/ds:Object/opc:TimeStamp/opc:EncodedTime", ns);
                if (values.Count != 1 || times.Count != 1) throw new InvalidDataException("Ambiguous signature/timestamp binding");
                byte[] signatureValue = Convert.FromBase64String(values[0].InnerText); byte[] token = Convert.FromBase64String(times[0].InnerText);
                if (signatureValue.Length > 16384 || token.Length > 262144 || !signature.SignatureValue.SequenceEqual(signatureValue)) throw new InvalidDataException("Signature value bounds or identity");
                VerifyResult verified = signature.Verify();
                var signed = new HashSet<string>(signature.SignedParts.Select(x => x.OriginalString), StringComparer.Ordinal);
                if (!package.PartExists(new Uri("/manifest.json", UriKind.Relative))) throw new InvalidDataException("Identity part required");
                var parts = new List<object>(); long total = 0;
                foreach (PackagePart part in package.GetParts())
                {
                    string uri = part.Uri.OriginalString;
                    if (!uri.StartsWith("/Contents/", StringComparison.Ordinal) && uri != "/manifest.json") continue;
                    using (Stream stream = part.GetStream(FileMode.Open, FileAccess.Read))
                    {
                        long bytes = stream.Length; total += bytes;
                        if (parts.Count >= 10000 || total > 1073741824) throw new InvalidDataException("Package part bound");
                        parts.Add(Obj("part_uri", uri, "bytes", bytes, "sha256", Hash(stream), "signed_part", signed.Contains(uri)));
                    }
                }
                var relationKeys = new HashSet<string>(StringComparer.Ordinal);
                foreach (PackageRelationshipSelector selector in signature.SignedRelationshipSelectors)
                    foreach (PackageRelationship rel in selector.Select(package)) relationKeys.Add(rel.SourceUri.OriginalString + "|" + rel.Id);
                var relations = new List<object>();
                foreach (PackagePart part in package.GetParts())
                {
                    if (part.Uri.OriginalString != "/manifest.json" && !part.Uri.OriginalString.StartsWith("/Contents/", StringComparison.Ordinal)) continue;
                    foreach (PackageRelationship rel in part.GetRelationships())
                    {
                        bool covered = relationKeys.Contains(rel.SourceUri.OriginalString + "|" + rel.Id) || signed.Contains(PackUriHelper.GetRelationshipPartUri(rel.SourceUri).OriginalString);
                        relations.Add(Obj("source_part", rel.SourceUri.OriginalString, "id", rel.Id, "internal", rel.TargetMode == TargetMode.Internal, "covered", covered));
                    }
                }
                if (signature.Signer == null) throw new InvalidDataException("Embedded publisher certificate required");
                using (var publisher = new X509Certificate2(signature.Signer))
                {
                    return Obj("facts_only", true, "admission_performed", false, "strict_criteria_satisfied", false,
                        "pending_policy", new string[] { "INDEPENDENT_PUBLISHER_ROOT_PIN", "INDEPENDENT_TSA_ROOT_PIN", "TSA_POLICY", "AUTHENTICODE_XML_SIGNER_POLICY_REVIEW" },
                        "input_sha256", inputHash, "opc_verify_result", verified.ToString(), "opc_signature_valid", verified == VerifyResult.Success,
                        "xmldsig_profile", Obj("signature_method", RsaSha256, "digest_method", Sha256, "canonicalization", C14n),
                        "manifest_identity_part_signed", signed.Contains("/manifest.json"),
                        "parts", parts, "all_consumable_parts_signed", parts.Count > 0 && parts.Cast<Dictionary<string, object>>().All(x => (bool)x["signed_part"]),
                        "relationships", relations, "all_consumable_relationships_covered", relations.Cast<Dictionary<string, object>>().All(x => (bool)x["covered"] && (bool)x["internal"]),
                        "publisher", CertificateFacts(publisher, CodeSigning), "timestamp", verified == VerifyResult.Success ?
                            Timestamp(token, signatureValue, publisher) : Obj("skipped", "OPC_SIGNATURE_FAILED"),
                        "store_installation_performed", false, "revocation_offline_ok", false);
                }
            }
        }
    }

    static string Json(object value)
    {
        if (value == null) return "null";
        var text = value as string;
        if (text != null)
        {
            var result = new StringBuilder("\"");
            foreach (char c in text) { if (c == '"' || c == '\\') result.Append('\\').Append(c); else if (c < 32 || c > 126) result.Append("\\u").Append(((int)c).ToString("x4")); else result.Append(c); }
            return result.Append('"').ToString();
        }
        if (value is bool) return (bool)value ? "true" : "false";
        var map = value as IDictionary;
        if (map != null) { var pairs = new List<string>(); foreach (DictionaryEntry pair in map) pairs.Add(Json(pair.Key) + ":" + Json(pair.Value)); return "{" + String.Join(",", pairs) + "}"; }
        var sequence = value as IEnumerable;
        if (sequence != null) { var items = new List<string>(); foreach (object item in sequence) items.Add(Json(item)); return "[" + String.Join(",", items) + "]"; }
        return Convert.ToString(value, CultureInfo.InvariantCulture);
    }

    static int Main(string[] args)
    {
        try { if (args.Length != 1) throw new ArgumentException("One VSIX path required"); Console.WriteLine(Json(Inspect(args[0]))); return 0; }
        catch (Exception error) { Console.WriteLine(Json(Obj("facts_only", true, "admission_performed", false, "strict_criteria_satisfied", false,
            "error_type", error.GetType().Name, "hresult", Hex(unchecked((uint)error.HResult))))); return 2; }
    }
}
