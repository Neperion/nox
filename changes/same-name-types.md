- **An error with two types of one name says which is which.** `cannot
  convert value of type '*Image' to '*Image'` now names the file that
  declares each `Image`. When the reason is a package that the program has
  twice, because two `build.nox` files take different versions of it, a
  second note says which file takes which. The errors for `==`, for
  branches that don't meet and for procedure types do the same.
