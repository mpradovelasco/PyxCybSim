# FIXME: before you push into master...
RUNTIMEDIR=C:/Program Files/OpenModelica1.26.0-dev-64bit/include/omc/c/
#COPY_RUNTIMEFILES=$(FMI_ME_OBJS:%= && (OMCFILE=% && cp $(RUNTIMEDIR)/$$OMCFILE.c $$OMCFILE.c))

fmu:
	rm -f 115.fmutmp/sources/CybSim_UseCases_Papers_PBPK_frmRyu2022_fullMod_init.xml
	cp -a "C:/Program Files/OpenModelica1.26.0-dev-64bit/share/omc/runtime/c/fmi/buildproject/"* 115.fmutmp/sources
	cp -a CybSim_UseCases_Papers_PBPK_frmRyu2022_fullMod_FMU.libs 115.fmutmp/sources/

